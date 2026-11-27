"""
Subgraph closure validation for INS/ERA transformations.

Per Dau's formalism, INS and ERA only apply to CLOSED subgraphs - subgraphs with
no connections to elements outside the subgraph. This module provides:

1. Validation: Check if a selection forms a closed subgraph
2. Expansion: Automatically expand incomplete selections to achieve closure
3. Feedback: Detailed information about missing elements and closure violations

Beta graph support
------------------
In Beta graphs, lines of identity (vertices) can cross cut boundaries.  An edge
in area B may reference a vertex defined in an ancestor area A.  When computing
closure *relative to area B*, such vertices are **free** — they need not be
included in the subgraph.  Pass ``context_area`` to ``analyze_closure`` to
enable this Beta-aware behaviour.
"""

from dataclasses import dataclass
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from egi_core_dau import ElementID, RelationalGraphWithCuts


@dataclass
class ClosureViolation:
    """Describes why a subgraph is not closed."""
    
    element_id: ElementID
    violation_type: str  # "edge_external_vertex", "vertex_external_edge", "cut_partial_contents"
    missing_elements: Set[ElementID]
    description: str


@dataclass
class ClosureAnalysis:
    """Result of analyzing subgraph closure."""
    
    is_closed: bool
    original_selection: FrozenSet[ElementID]
    closed_subgraph: FrozenSet[ElementID]  # Expanded to closure
    violations: List[ClosureViolation]
    added_elements: Set[ElementID]  # Elements added to achieve closure
    # The part of ``added_elements`` that the selection does not name: what is
    # left once the contents of each selected cut are set aside. A cut names
    # everything in it; a vertex does not name its edges. Non-empty means the
    # closure is a LARGER move than the one named (the author's ruling R3).
    enlargement: FrozenSet[ElementID] = frozenset()
    
    def get_summary(self) -> str:
        """Get human-readable summary of closure analysis."""
        if self.is_closed and not self.added_elements:
            return "✓ Selection forms a closed subgraph"
        elif self.is_closed and self.added_elements:
            count = len(self.added_elements)
            return f"✓ Selection expanded to closure (+{count} elements)"
        else:
            violation_count = len(self.violations)
            return f"✗ Selection cannot form closed subgraph ({violation_count} violations)"


class SubgraphClosureValidator:
    """
    Validates and expands subgraphs to ensure closure per Dau's requirements.
    
    A closed subgraph must satisfy:
    1. All edges in subgraph connect only to vertices in subgraph
       (Beta: vertices in ancestor areas of context_area are free)
    2. All vertices in subgraph that have edges in the SAME area
       must have those edges in subgraph
    3. All cuts in subgraph must have their full contents in subgraph
    4. Ligatures connecting vertices must be fully contained
    """
    
    def __init__(self, egi: RelationalGraphWithCuts):
        self.egi = egi
        self._edge_ids = {e.id for e in egi.E}
        self._vertex_ids = {v.id for v in egi.V}
        self._cut_ids = {c.id for c in egi.Cut}
        # Pre-compute element-to-area mapping for Beta checks
        self._elem_area: Dict[ElementID, ElementID] = {}
        for area_id, contents in egi.area.items():
            for eid in contents:
                self._elem_area[eid] = area_id
    
    def _is_ancestor_area(self, ancestor: ElementID, descendant: ElementID) -> bool:
        """Return True if *ancestor* is the same as or encloses *descendant*."""
        current = descendant
        seen: Set[ElementID] = set()
        while current is not None and current not in seen:
            if current == ancestor:
                return True
            seen.add(current)
            if current == self.egi.sheet:
                return current == ancestor
            current = self._elem_area.get(current)
        return False

    def _vertex_is_free(self, vertex_id: ElementID,
                        context_area: Optional[ElementID]) -> bool:
        """Return True if *vertex_id* is in a strict ancestor of *context_area*.

        Free vertices live in an enclosing scope — they need not be included
        in the subgraph when computing closure relative to *context_area*.
        """
        if context_area is None:
            return False  # No Beta context — all vertices required
        v_area = self._elem_area.get(vertex_id)
        if v_area is None:
            return False
        if v_area == context_area:
            return False  # Same area — not free
        return self._is_ancestor_area(v_area, context_area)

    def analyze_closure(self, selection: FrozenSet[ElementID],
                       allow_expansion: bool = True,
                       context_area: Optional[ElementID] = None,
                       for_erasure: bool = False,
                       edges_alone: bool = False) -> ClosureAnalysis:
        """
        Analyze if selection forms a closed subgraph.

        Args:
            selection: Selected element IDs
            allow_expansion: If True, automatically expand to achieve closure
            context_area: (Beta) The area in which the subgraph resides.
                When provided, vertices in strict ancestor areas are treated
                as free and need not be included in the subgraph.
            for_erasure: If True, a selected vertex requires *every* edge
                that references it in the closure, regardless of area —
                erasing the vertex would otherwise leave those edges
                dangling. When False (default, suitable for insertion-like
                operations), the Beta-aware ``context_area`` skip applies
                and edges in non-matching areas of the vertex are treated
                as independent. See issue #9.
            edges_alone: If True, a selected edge requires none of its
                vertices: the edge clause of Dau's erasure (Def 15.2, p.165)
                sets V^(e) := V, so a vertex stays even when the edge was its
                last. ERA passes this. When False (default) an edge carries
                each vertex that the selection would otherwise leave
                isolated, which is the Def 12.10 subgraph the other rules
                act on.

        Returns:
            ClosureAnalysis with validation results and expansion details
        """
        if not selection:
            return ClosureAnalysis(
                is_closed=True,
                original_selection=selection,
                closed_subgraph=selection,
                violations=[],
                added_elements=set()
            )
        
        # Start with original selection
        current_subgraph = set(selection)
        violations = []
        added_in_pass = set()
        
        # Iteratively expand until closure or no more expansions possible
        max_iterations = 100  # Prevent infinite loops
        for iteration in range(max_iterations):
            violations_this_pass = []
            added_in_pass = set()
            
            # Check each element for closure violations
            for elem_id in list(current_subgraph):
                if elem_id in self._edge_ids:
                    # Edge closure: all vertices in ν mapping must be included
                    # (Beta: vertices in ancestor areas are free) — unless the
                    # caller erases edges alone (Def 15.2, p.165).
                    edge_violations = [] if edges_alone else self._check_edge_closure(
                        elem_id, current_subgraph, context_area)
                    if edge_violations:
                        violations_this_pass.extend(edge_violations)
                        if allow_expansion:
                            # Add missing vertices
                            for v in edge_violations:
                                added_in_pass.update(v.missing_elements)
                
                elif elem_id in self._vertex_ids:
                    # Vertex closure: all connecting edges must be included
                    # (Beta: only edges in the same area, unless for_erasure)
                    vertex_violations = self._check_vertex_closure(
                        elem_id, current_subgraph, context_area, for_erasure)
                    if vertex_violations:
                        violations_this_pass.extend(vertex_violations)
                        if allow_expansion:
                            # Add missing edges
                            for v in vertex_violations:
                                added_in_pass.update(v.missing_elements)
                
                elif elem_id in self._cut_ids:
                    # Cut closure: all contents must be included
                    cut_violations = self._check_cut_closure(elem_id, current_subgraph)
                    if cut_violations:
                        violations_this_pass.extend(cut_violations)
                        if allow_expansion:
                            # Add missing contents
                            for v in cut_violations:
                                added_in_pass.update(v.missing_elements)
            
            # Check for ligatures (identity connections between vertices)
            ligature_violations = self._check_ligature_closure(current_subgraph)
            if ligature_violations:
                violations_this_pass.extend(ligature_violations)
                # Note: Ligatures are edges, already handled by edge/vertex checks
            
            violations.extend(violations_this_pass)
            
            # If no expansions needed, we're done
            if not added_in_pass:
                break
            
            # Expand subgraph with added elements
            current_subgraph.update(added_in_pass)
        
        # Final validation
        is_closed = self._is_truly_closed(
            frozenset(current_subgraph), context_area, for_erasure, edges_alone)
        
        total_added = current_subgraph - set(selection)
        
        return ClosureAnalysis(
            is_closed=is_closed,
            original_selection=selection,
            closed_subgraph=frozenset(current_subgraph),
            violations=violations if not is_closed else [],
            added_elements=total_added,
            enlargement=frozenset(current_subgraph - self.named_by(selection)),
        )

    def named_by(self, selection) -> Set[ElementID]:
        """``selection`` with the whole contents of every cut in it — what the
        selection names. A cut is named with everything it encloses (Dau
        Def 12.10, p.134: the subgraph's cuts bring their areas); nothing else
        brings anything."""
        out, stack = set(), list(selection)
        while stack:
            x = stack.pop()
            if x not in out:
                out.add(x)
                if x in self._cut_ids:
                    stack.extend(self.egi.area.get(x, ()))
        return out

    def proposed_selection(self, analysis: ClosureAnalysis
                           ) -> Optional[FrozenSet[ElementID]]:
        """The closure of an enlarged selection, in the form a caller can name
        — or None when naming it would not help.

        The form is the closure's outermost elements: a cut stands for its
        contents, so the contents are left out. None when those elements do
        not stand in one area, because every rule that takes a selection wants
        it in one context: the closure of a line with a hook inside a cut
        reaches into that cut, and no single move erases or copies it."""
        if not analysis.is_closed or not analysis.enlargement:
            return None
        closed = analysis.closed_subgraph
        tops = frozenset(x for x in closed
                         if self._elem_area.get(x) not in closed)
        if len({self._elem_area.get(x) for x in tops}) != 1:
            return None
        return tops

    def describe_enlargement(self, analysis: ClosureAnalysis,
                             verb: str = "erase") -> str:
        """The refusal a rule gives a selection whose closure is larger than
        what it names, with the closure offered where it can be named (R3)."""
        lines = []
        for vertex_id in sorted(analysis.original_selection):
            if vertex_id not in self._vertex_ids:
                continue
            left = sorted(
                e.id for e in self.egi.E
                if vertex_id in self.egi.nu.get(e.id, ())
                and e.id in analysis.enlargement)
            if left:
                names = ", ".join(
                    f"{self.egi.rel.get(e, '?')} ({e})" for e in left[:4])
                more = f" and {len(left) - 4} more" if len(left) > 4 else ""
                lines.append(
                    f"vertex {vertex_id} is named without {len(left)} edge(s) "
                    f"on it: {names}{more}")
        what = "; ".join(lines) or (
            f"the selection does not name {len(analysis.enlargement)} "
            f"element(s) its closure needs")
        proposal = self.proposed_selection(analysis)
        if proposal is None:
            offer = (f"Its closure reaches into another context, so no single "
                     f"move can {verb} it: {verb} the edges first, each where "
                     f"its own rule allows.")
        else:
            offer = (f"To {verb} the closed subgraph this selection generates "
                     f"({len(analysis.closed_subgraph)} elements), name it: add "
                     f"{', '.join(sorted(analysis.enlargement))} to the selection.")
        return (f"The selection is not a closed subgraph (Dau Def 12.10, p.134): "
                f"{what}. {offer}")
    
    def _vertex_has_external_connections(
        self, vertex_id: ElementID, edge_id: ElementID,
        current_subgraph: Set[ElementID]
    ) -> bool:
        """Return True if *vertex_id* connects to any edge (other than *edge_id*)
        that is NOT already in *current_subgraph*.

        Such a vertex will remain connected after the subgraph is erased and
        need not be pulled into it.
        """
        for e in self.egi.E:
            if e.id == edge_id:
                continue
            if vertex_id in self.egi.nu.get(e.id, ()) and e.id not in current_subgraph:
                return True
        return False

    def _check_edge_closure(self, edge_id: ElementID,
                           current_subgraph: Set[ElementID],
                           context_area: Optional[ElementID] = None
                           ) -> List[ClosureViolation]:
        """Check if edge has all its required vertices in subgraph.

        A vertex endpoint is required unless it is:
        (a) already in the subgraph,
        (b) free via Beta ancestor-area scoping, OR
        (c) "semi-free": it has other connecting edges outside the subgraph,
            meaning it will remain connected after this subgraph is erased.

        Rule (c) allows erasing a predicate edge (e.g. "Cat") without forcing
        erasure of a shared line-of-identity vertex that also connects to other
        predicates (e.g. "On").  Vertices that connect *only* to selected edges
        are still required so they are erased together, not left isolated.
        """
        violations = []
        vertex_sequence = self.egi.nu.get(edge_id, ())

        missing_vertices = set()
        for vertex_id in vertex_sequence:
            if vertex_id not in current_subgraph:
                # (b) Beta: skip free vertices in ancestor area
                if self._vertex_is_free(vertex_id, context_area):
                    continue
                # (c) Semi-free: vertex has other connections outside subgraph
                if self._vertex_has_external_connections(vertex_id, edge_id, current_subgraph):
                    continue
                missing_vertices.add(vertex_id)

        if missing_vertices:
            relation = self.egi.rel.get(edge_id, "?")
            violations.append(ClosureViolation(
                element_id=edge_id,
                violation_type="edge_external_vertex",
                missing_elements=missing_vertices,
                description=f"Edge {relation}({edge_id}) connects to vertices outside subgraph: {missing_vertices}"
            ))

        return violations

    def _check_vertex_closure(self, vertex_id: ElementID,
                             current_subgraph: Set[ElementID],
                             context_area: Optional[ElementID] = None,
                             for_erasure: bool = False,
                             ) -> List[ClosureViolation]:
        """A selected vertex requires connecting edges in the closure.

        Insertion (``for_erasure=False``) with a Beta context: only edges
        in the same area as the vertex are required. Edges in descendant
        or sibling areas can be treated as independent because newly
        inserting a vertex does not affect pre-existing edges.

        Erasure (``for_erasure=True``): every edge that references the
        vertex must be in the closure, regardless of area — otherwise
        erasing the vertex would leave those edges with a dangling
        reference. See issue #9.
        """
        violations = []
        missing_edges = set()
        v_area = self._elem_area.get(vertex_id)

        for edge in self.egi.E:
            vertex_sequence = self.egi.nu.get(edge.id, ())
            if vertex_id in vertex_sequence:
                # Beta: only require edges in the same area as the vertex
                # — but only when the operation is non-destructive. Erasure
                # cannot leave referencing edges behind.
                if context_area is not None and not for_erasure:
                    e_area = self._elem_area.get(edge.id)
                    if e_area != v_area:
                        continue  # Edge in a different area — independent

                if edge.id not in current_subgraph:
                    missing_edges.add(edge.id)

        if missing_edges:
            violations.append(ClosureViolation(
                element_id=vertex_id,
                violation_type="vertex_external_edge",
                missing_elements=missing_edges,
                description=f"Vertex {vertex_id} has connecting edges outside subgraph: {missing_edges}"
            ))

        return violations
    
    def _check_cut_closure(self, cut_id: ElementID,
                          current_subgraph: Set[ElementID]) -> List[ClosureViolation]:
        """Check if cut has all its contents in subgraph."""
        violations = []
        cut_contents = self.egi.area.get(cut_id, frozenset())
        
        missing_contents = set()
        for content_id in cut_contents:
            if content_id not in current_subgraph:
                missing_contents.add(content_id)
        
        if missing_contents:
            violations.append(ClosureViolation(
                element_id=cut_id,
                violation_type="cut_partial_contents",
                missing_elements=missing_contents,
                description=f"Cut {cut_id} has contents outside subgraph: {missing_contents}"
            ))
        
        return violations
    
    def _check_ligature_closure(self, current_subgraph: Set[ElementID]) -> List[ClosureViolation]:
        """
        Check ligature closure.
        
        Ligatures are special identity edges connecting vertices. If vertices are
        connected by a ligature (identity relation), the ligature edge must be
        in the subgraph if both vertices are.
        """
        violations = []
        
        # Find all identity edges (ligatures)
        for edge in self.egi.E:
            relation = self.egi.rel.get(edge.id)
            if relation == "=" or str(relation).lower() == "identity":
                vertex_sequence = self.egi.nu.get(edge.id, ())
                
                # Check if both ends are in subgraph
                vertices_in_subgraph = [v for v in vertex_sequence if v in current_subgraph]
                
                if len(vertices_in_subgraph) == len(vertex_sequence) and len(vertices_in_subgraph) > 1:
                    # All vertices of ligature are in subgraph
                    if edge.id not in current_subgraph:
                        violations.append(ClosureViolation(
                            element_id=edge.id,
                            violation_type="ligature_external",
                            missing_elements={edge.id},
                            description=f"Ligature {edge.id} connects vertices in subgraph but is not included"
                        ))
        
        return violations
    
    def _is_truly_closed(self, subgraph: FrozenSet[ElementID],
                         context_area: Optional[ElementID] = None,
                         for_erasure: bool = False,
                         edges_alone: bool = False) -> bool:
        """Final strict validation that subgraph is closed.

        Edge rule: a vertex endpoint is OK to omit if (b) it is Beta-free or
        (c) it has other connecting edges outside the subgraph (semi-free) —
        and always when ``edges_alone`` (the edge clause of erasure).

        Vertex rule: every connecting edge must be in the subgraph. With a
        Beta ``context_area`` and ``for_erasure=False``, only same-area
        edges are required. With ``for_erasure=True``, every edge
        referencing the vertex is required regardless of area (issue #9).

        Cut rule: a cut must include all of its contents.
        """
        # Cut rule
        subgraph_cuts = {c_id for c_id in subgraph if c_id in self._cut_ids}
        for cut_id in subgraph_cuts:
            for content_id in self.egi.area.get(cut_id, frozenset()):
                if content_id not in subgraph:
                    return False

        # Edge rule: check each edge in the subgraph
        subgraph_edges = set() if edges_alone else {
            e_id for e_id in subgraph if e_id in self._edge_ids}
        for edge_id in subgraph_edges:
            for vertex_id in self.egi.nu.get(edge_id, ()):
                if vertex_id not in subgraph:
                    if self._vertex_is_free(vertex_id, context_area):
                        continue
                    if self._vertex_has_external_connections(vertex_id, edge_id, subgraph):
                        continue
                    return False

        # Vertex rule: each selected vertex requires connecting edges. With
        # a Beta context_area and not for_erasure, only same-area edges are
        # required; for erasure, every referencing edge must be included.
        subgraph_vertices = {v_id for v_id in subgraph if v_id in self._vertex_ids}
        for vertex_id in subgraph_vertices:
            v_area = self._elem_area.get(vertex_id)
            for edge in self.egi.E:
                vertex_sequence = self.egi.nu.get(edge.id, ())
                if vertex_id in vertex_sequence:
                    if context_area is not None and not for_erasure:
                        e_area = self._elem_area.get(edge.id)
                        if e_area != v_area:
                            continue
                    if edge.id not in subgraph:
                        return False

        return True
    
    def get_expansion_description(self, analysis: ClosureAnalysis) -> str:
        """Get detailed description of what was added to achieve closure."""
        if not analysis.added_elements:
            return "No expansion needed - selection is already closed"
        
        lines = ["Elements added to achieve closure:"]
        
        for elem_id in sorted(analysis.added_elements, key=str):
            if elem_id in self._edge_ids:
                relation = self.egi.rel.get(elem_id, "?")
                vertex_seq = self.egi.nu.get(elem_id, ())
                lines.append(f"  • Edge: {relation}({elem_id}) connecting {list(vertex_seq)}")
            elif elem_id in self._vertex_ids:
                lines.append(f"  • Vertex: {elem_id}")
            elif elem_id in self._cut_ids:
                lines.append(f"  • Cut: {elem_id}")
            else:
                lines.append(f"  • Element: {elem_id}")
        
        return "\n".join(lines)
    
    def validate_for_transformation(self, selection: FrozenSet[ElementID],
                                   rule_name: str,
                                   context_area: Optional[ElementID] = None
                                   ) -> Tuple[bool, str, FrozenSet[ElementID]]:
        """
        Validate selection for INS/ERA transformation.
        
        Args:
            selection: Selected elements
            rule_name: Transformation rule (INS or ERA)
            context_area: (Beta) The operating area; vertices in ancestor
                areas are treated as free.
            
        Returns:
            (is_valid, message, expanded_selection). For ERA a selection whose
            closure is larger than what it names is invalid, and the third
            item is then the closure offered in its place (the selection
            itself where no closure can be named in one context).
        """
        if rule_name not in ["INS", "ERA"]:
            return True, "Not an INS/ERA rule", selection
        
        if not selection:
            return False, "No elements selected", selection
        
        # Analyze closure. ERA must pull in every referencing edge to avoid
        # leaving dangling references after vertex removal; INS does not.
        # ERA also erases an edge without its vertices (Def 15.2, p.165).
        analysis = self.analyze_closure(selection, allow_expansion=True,
                                        context_area=context_area,
                                        for_erasure=(rule_name == "ERA"),
                                        edges_alone=(rule_name == "ERA"))
        
        # ERA takes what is named: a closure larger than that is refused, and
        # handed back as the selection to name instead (the author's ruling R3).
        if analysis.is_closed and rule_name == "ERA" and analysis.enlargement:
            return (False, self.describe_enlargement(analysis, "erase"),
                    self.proposed_selection(analysis) or selection)

        if analysis.is_closed:
            if analysis.added_elements:
                count = len(analysis.added_elements)
                expansion_desc = self.get_expansion_description(analysis)
                message = f"✓ Selection expanded to closure (+{count} elements)\n{expansion_desc}"
                return True, message, analysis.closed_subgraph
            else:
                return True, "✓ Selection forms a closed subgraph", selection
        else:
            # Could not achieve closure
            violation_desc = "\n".join(v.description for v in analysis.violations[:3])
            message = f"✗ Selection cannot form closed subgraph:\n{violation_desc}"
            return False, message, selection


def top_elements(egi: RelationalGraphWithCuts, selection) -> FrozenSet[ElementID]:
    """``selection`` without what its own cuts already bring.

    A subgraph that contains a cut contains the cut's whole area (Dau
    Def 12.10, p.134), so a cut named together with some of its contents names
    the same subgraph as the cut alone. This is the one reading of a selection
    every rule that takes one starts from, by the protocol and by the engine's
    own way alike: an element standing anywhere inside a named cut is dropped,
    and what is left are the selection's outermost elements. Nothing is added,
    and an element inside a cut that is NOT named is kept where it stands — so
    a selection whose top elements stand in two areas still names no subgraph
    of one context, and the rules still refuse it.

    Until 2026-11-27 each rule read such a selection its own way: the protocol
    refused it for all four rules, and the engine's own way took it for ERA,
    refused it for DC+, and for IT+ and IT- performed moves other than the one
    named (specification 2026-11-25, section 3.3h).
    """
    selection = frozenset(selection)
    cuts = {x for x in selection if x in egi.area and x != egi.sheet}
    if not cuts:
        return selection
    parent = {x: area for area, contents in egi.area.items() for x in contents}

    def brought(x) -> bool:
        area = parent.get(x)
        while area is not None:
            if area in cuts:
                return True
            area = parent.get(area)
        return False

    return frozenset(x for x in selection if not brought(x))


def create_validator(egi: RelationalGraphWithCuts) -> SubgraphClosureValidator:
    """Factory function to create a closure validator."""
    return SubgraphClosureValidator(egi)
