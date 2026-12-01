"""
Formal EG transformation rules implementing precise Peirce-Dau formalism.
Each rule has clear preconditions, transformations, and postconditions.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum
from itertools import combinations
from typing import Any, Dict, FrozenSet, List, Optional, Set, Tuple

from frozendict import frozendict

from egi_core_dau import (
    AlphabetDAU,
    AreaPolarity,
    Cut,
    Edge,
    ElementID,
    RelationalGraphWithCuts,
    Vertex,
)
from graph_isomorphism_engine import IsomorphismValidator
from subgraph_closure_validator import SubgraphClosureValidator, top_elements


# ---------------------------------------------------------------------------
# Shared reconstruction + quotation-boundary discipline (B-min, 2026-07-16)
# ---------------------------------------------------------------------------


def _extended_alphabet(source_alphabet, rel, nu, rho):
    """Grow an alphabet to cover a rebuilt graph's vocabulary.

    A transformation may lawfully introduce new relation names (INS of a new
    fact) or constants; the alphabet describes the graph's language, it does
    not close it. Arity conflicts on an already-declared name still refuse at
    validation (Dau's arity discipline)."""
    if source_alphabet is None:
        return None
    declared = source_alphabet.C | source_alphabet.F | source_alphabet.R
    new_rels = set(rel.values()) - declared
    consts = {v for v in rho.values() if v is not None}
    new_consts = consts - source_alphabet.C
    if not new_rels and not new_consts:
        return source_alphabet
    ar = dict(source_alphabet.ar)
    for eid, name in rel.items():
        if name in new_rels and name not in ar:
            ar[name] = len(nu.get(eid, ()))
    for c in new_consts:
        ar.setdefault(c, 1)
    return AlphabetDAU(
        C=source_alphabet.C | frozenset(new_consts),
        F=source_alphabet.F,
        R=source_alphabet.R | frozenset(new_rels),
        ar=frozendict(ar),
    )


def _rebuild_graph(
    source: RelationalGraphWithCuts,
    *,
    V=None,
    E=None,
    nu=None,
    cuts=None,
    area=None,
    rel=None,
    sort=None,
) -> RelationalGraphWithCuts:
    """Rebuild a graph from ``source`` with replaced components, always
    forwarding ``alphabet``/``rho``/``sort``/``quotation`` pruned to the
    surviving elements.

    This is the single reconstruction path for every rule — the six Dau
    rules here (DC-/ERA/IT+/IT-/…) and, since docket item ③ (2026-07-19),
    the Chapter 16 ligature/vertex-splitting rules
    (``ligature_manipulation_rules.py``, ``vertex_splitting_merging_rules.py``)
    as well. It also repairs the historical kwarg-omission wart: those
    modules used to construct the result graph without ``alphabet``/``rho``,
    silently dropping constants metadata on rho-bearing graphs (author-
    ratified fix, 2026-07-16)."""
    V = source.V if V is None else V
    E = source.E if E is None else E
    nu = source.nu if nu is None else nu
    cuts = source.Cut if cuts is None else cuts
    area = source.area if area is None else area
    rel = source.rel if rel is None else rel
    v_ids = {v.id for v in V}
    c_ids = {c.id for c in cuts}
    base_sort = source.sort if sort is None else sort
    new_rho = frozendict({k: v for k, v in source.rho.items() if k in v_ids})
    # A quotation unit (flagged cut, quoting name) is erased whole or not at
    # all. If only one half survives the reconstruction, the surviving half
    # would stand unflagged/dangling — a mention silently demoted to an
    # assertion. Refuse the split rather than pruning it away quietly.
    surviving_quotation = {}
    for k, v in source.quotation.items():
        cut_alive, name_alive = k in c_ids, v in v_ids
        if cut_alive and name_alive:
            surviving_quotation[k] = v
        elif cut_alive or name_alive:
            raise ValueError(
                f"quotation unit split by reconstruction: cut {k} "
                f"{'survives' if cut_alive else 'gone'}, name {v} "
                f"{'survives' if name_alive else 'gone'} — a quotation is "
                "erased whole or not at all"
            )
    return RelationalGraphWithCuts(
        V=V,
        E=E,
        nu=nu,
        sheet=source.sheet,
        Cut=cuts,
        area=area,
        rel=rel,
        alphabet=_extended_alphabet(source.alphabet, rel, nu, new_rho),
        rho=new_rho,
        sort=frozendict({k: v for k, v in base_sort.items() if k in v_ids}),
        quotation=frozendict(surviving_quotation),
    )


def _inside_quotation(egi: RelationalGraphWithCuts, element_id: ElementID) -> bool:
    """True when the element lies inside a quotation area (any enclosing cut
    is quotation-flagged)."""
    try:
        ctx = egi.get_context(element_id)
    except ValueError:
        return False
    while True:
        if ctx in egi.quotation:
            return True
        if ctx == egi.sheet:
            return False
        try:
            ctx = egi.get_context(ctx)
        except ValueError:
            return False


def _refuse_quotation_boundary(
    egi: RelationalGraphWithCuts,
    target_area: ElementID,
    selected_subgraph: FrozenSet[ElementID],
    *,
    allow_whole_unit: bool = False,
    deep: bool = False,
) -> Optional[str]:
    """The mention-not-use discipline (B-min): quoted ink asserts nothing, so
    no rule operates inside a quotation area, and the quotation apparatus
    (flagged cut + quoting name) moves only as a whole unit where a rule
    admits it at all.

    Returns a refusal message, or None when the operation is admissible.
    No-ops (returns None immediately) on a first-order graph.

    allow_whole_unit: the rule may take a complete unit (both the flagged cut
        and its quoting name selected together) — ERA of the whole exhibit,
        DC+ around it. When False any touch of the apparatus is refused
        (IT+/IT- at B-min: iterating or deiterating a quotation is a named
        limit, not a licensed move).
    deep: additionally refuse a selected plain cut whose interior carries
        quotation apparatus (the copy paths would silently degrade the copy
        to an unflagged cut + unsorted name)."""
    if not egi.quotation:
        return None
    # The target area must not be (or lie inside) a quotation area.
    current = target_area
    while True:
        if current in egi.quotation:
            return (
                f"Target area lies within quotation area {current}: quoted ink "
                f"asserts nothing, so no rule operates there (mention, not use)"
            )
        if current == egi.sheet:
            break
        try:
            current = egi.get_context(current)
        except ValueError:
            break
    quoting_names = {v: c for c, v in egi.quotation.items()}
    for elem in selected_subgraph:
        if elem in egi.quotation or elem in quoting_names:
            continue  # unit membership handled below
        if _inside_quotation(egi, elem):
            return (
                f"Selection reaches inside a quotation area ({elem}): quoted "
                f"ink is opaque to the calculus"
            )
    for elem in selected_subgraph:
        if elem in egi.quotation:
            if not allow_whole_unit:
                return (
                    f"Quotation area {elem} cannot take part in this rule "
                    f"(a B-min limit: the exhibit is erased whole or left alone)"
                )
            name_id = egi.quotation[elem]
            if name_id not in selected_subgraph:
                return (
                    f"Quotation area {elem} selected without its quoting name "
                    f"{name_id}: the quotation moves only as a whole unit"
                )
        elif elem in quoting_names:
            if not allow_whole_unit:
                return (
                    f"Quoting name {elem} cannot take part in this rule "
                    f"(a B-min limit: the exhibit is erased whole or left alone)"
                )
            cut_id = quoting_names[elem]
            if cut_id not in selected_subgraph:
                return (
                    f"Quoting name {elem} selected without its oval {cut_id}: "
                    f"the quotation moves only as a whole unit"
                )
    if deep:
        cut_ids = {c.id for c in egi.Cut}
        for elem in selected_subgraph:
            if elem in cut_ids and elem not in egi.quotation:
                interior = egi.get_full_context(elem)
                touched = sorted(
                    e
                    for e in interior
                    if e in egi.quotation or e in quoting_names
                )
                if touched:
                    return (
                        f"Selected cut {elem} encloses quotation apparatus "
                        f"({touched[0]}): copying would silently degrade the "
                        f"exhibit (a B-min limit)"
                    )
    return None


@dataclass
class TransformationContext:
    """Context information for applying a transformation."""

    source_egi: RelationalGraphWithCuts
    target_area: ElementID
    selected_subgraph: FrozenSet[ElementID]
    area_polarity: AreaPolarity
    nesting_depth: int
    # DC+ only: when True and ``selected_subgraph`` is empty, insert a *truly
    # empty* double cut (around nothing) in ``target_area`` rather than falling
    # back to enclosing the whole area.  Distinguishes "a double negative at
    # this spot, around nothing" from the convenience "wrap the whole area".
    enclose_empty: bool = False
    # INS only: the EGIF content to insert. INS inserts *new* content, so what
    # goes in cannot be named by ids of elements already present — which is what
    # ``selected_subgraph`` holds. The interaction protocol has always set this
    # attribute dynamically; declaring it makes the engine path (and the web
    # route behind it) able to say what to insert at all.
    insertion_egif: Optional[str] = None
    # IT+ only: pairs (v, w). The copy of v — a vertex of the iterated subgraph
    # standing directly in its context — is joined by a fresh identity edge to
    # w, a vertex already in the target context with wΘv (Dau Def 15.2, p.164:
    # the sets W_v and the edges F).
    links: Tuple[Tuple[ElementID, ElementID], ...] = ()
    # INS_EDGE only: the vertices the new edge hooks, in argument order — ν(e).
    # A vertex may recur. ``selected_subgraph`` is a set and can say neither;
    # the relation's name travels in ``insertion_egif``, as a constant's does.
    edge_vertices: Tuple[ElementID, ...] = ()


@dataclass
class TransformationResult:
    """Result of applying a transformation rule."""

    success: bool
    result_egi: Optional[RelationalGraphWithCuts]
    error_message: Optional[str]
    changes_made: Dict[str, Any]


class FormalTransformationRule(ABC):
    """Abstract base class for formal EG transformation rules."""

    @abstractmethod
    def get_rule_name(self) -> str:
        """Get the name of this transformation rule."""
        pass

    @abstractmethod
    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """Check if the rule can be applied in the given context."""
        pass

    @abstractmethod
    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        """Apply the transformation rule to create a new EGI."""
        pass

    def is_closed_subgraph(
        self, egi: RelationalGraphWithCuts, subgraph: FrozenSet[ElementID]
    ) -> bool:
        """Check if subgraph is closed per Dau's Definition (no external connections)."""
        # A subgraph is closed if no edge in the subgraph has a vertex outside the subgraph
        subgraph_edges = {e_id for e_id in subgraph if any(e.id == e_id for e in egi.E)}

        for edge_id in subgraph_edges:
            vertex_sequence = egi.nu.get(edge_id, ())
            for vertex_id in vertex_sequence:
                # If edge connects to vertex outside subgraph, it's not closed
                if vertex_id not in subgraph:
                    return False

        return True

    def calculate_area_polarity(
        self, egi: RelationalGraphWithCuts, area_id: ElementID
    ) -> Tuple[AreaPolarity, int]:
        """Calculate the polarity and nesting depth of an area.

        Delegates to the canonical ``egi.area_polarity()`` method.
        """
        return egi.area_polarity(area_id)


class DoubleCutInsertionRule(FormalTransformationRule):
    """DC+ (Dau §14.3): Double Cut Insertion Rule.

    Inserts a pair of nested cuts around any subgraph (or around nothing,
    yielding two empty nested cuts) in any area regardless of polarity.
    Because a double cut is semantically transparent — the two negations
    cancel — the rule is truth-preserving in all polarities.

    Preconditions (Dau §14.3):
        - The target area must exist in the EGI.
        - The selection's top elements must live directly in the target
          area. A cut names everything in it (Def 12.10, p.132), so an
          element inside a selected cut may be named too and changes nothing;
          an element inside a cut that is not selected is refused.
        - The result must be an EGI (Def 15.2, p.162), so dominating nodes
          (Def 12.5, p.123) must survive: a vertex may move inside the double
          cut only together with all of its edges, each one selected or
          inside a selected cut.

    Result: a new outer cut O and inner cut I are created; O lives in
    target_area, I lives inside O, and the selected subgraph moves inside I.
    """

    def get_rule_name(self) -> str:
        return "DC+ (Double Cut Insertion)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """
        DC+ can be applied in any area to enclose a subgraph (including empty),
        provided the target area exists, the selection lies directly in it, the
        B-min quotation boundary allows it, and the result is an EGI (Def 15.2,
        p.162): dominating nodes (Def 12.5, p.123) must survive, so a vertex
        may move inside the double cut only together with all of its edges,
        each one selected or inside a selected cut.
        """
        # Verify target area exists
        if context.target_area not in context.source_egi.area:
            return False, f"Target area {context.target_area} does not exist"

        # Verify the selection stands in the target area. A cut names
        # everything in it (Def 12.10, p.132), so what a selected cut already
        # brings is dropped first: until 2026-11-27 a cut named with some of
        # its contents was refused here.
        selected = top_elements(context.source_egi, context.selected_subgraph)
        area_contents = context.source_egi.area.get(context.target_area, frozenset())
        if not selected.issubset(area_contents):
            return False, "Selected subgraph contains elements not in target area"

        # B-min: never inside a quotation area; a quotation unit encloses whole
        refusal = _refuse_quotation_boundary(
            context.source_egi,
            context.target_area,
            selected,
            allow_whole_unit=True,
        )
        if refusal:
            return False, refusal

        # Def 15.2 double cuts (p.162, 164) insert c1, c2 only where the result is an
        # EGI, and Def 12.5 (p.123) needs ctx(e) <= ctx(v) for every edge e on
        # every vertex v. A vertex may therefore move inside the double cut only
        # together with all of its edges: each one selected, or inside a
        # selected cut.
        egi = context.source_egi
        moved, stack = set(), list(selected)
        while stack:
            x = stack.pop()
            if x not in moved:
                moved.add(x)
                stack.extend(egi.area.get(x, ()))
        for edge_id, sequence in egi.nu.items():
            if edge_id not in moved and any(v in moved for v in sequence):
                return False, (
                    f"DC+ would move a vertex inside the double cut while its edge "
                    f"{edge_id} stays outside (Dau Def 15.2, p.162, 164; Def 12.5, p.123)"
                )

        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        """Apply DC+ by inserting a pair of nested cuts around the selected elements.

        If ``context.selected_subgraph`` is non-empty, those elements are moved
        inside the new inner cut.  If empty and ``context.enclose_empty`` is set,
        an empty double cut is inserted around nothing in ``context.target_area``.
        If empty and ``enclose_empty`` is False, all elements currently in
        ``context.target_area`` are enclosed instead (the convenience default).

        Args:
            context: Transformation context carrying the source EGI, the target
                area, and the (possibly empty) subgraph to enclose.

        Returns:
            TransformationResult with ``success=True`` and a new
            RelationalGraphWithCuts in which an outer cut and an inner cut have
            been added, or ``success=False`` with an ``error_message`` when
            preconditions fail.
        """
        precondition_ok, error_msg = self.check_preconditions(context)
        if not precondition_ok:
            return TransformationResult(False, None, error_msg, {})

        try:
            import uuid
            egi = context.source_egi

            # Create two new cuts with unique IDs
            outer_cut_id = ElementID(f"cut_{uuid.uuid4().hex[:8]}")
            inner_cut_id = ElementID(f"cut_{uuid.uuid4().hex[:8]}")

            outer_cut = Cut(outer_cut_id)
            inner_cut = Cut(inner_cut_id)

            # Get elements to enclose.  Three cases:
            #   1. A non-empty selection → enclose exactly those elements.
            #   2. Empty selection + ``enclose_empty`` → a truly empty double
            #      cut around nothing (a double negative at this spot), even in
            #      a non-empty area.
            #   3. Empty selection, no ``enclose_empty`` → the convenience
            #      default: enclose every element currently in the target area.
            if context.selected_subgraph:
                # The selection's top elements: a selected cut moves with
                # everything in it, named or not.
                elements_to_enclose = top_elements(egi, context.selected_subgraph)
            elif getattr(context, "enclose_empty", False):
                elements_to_enclose = frozenset()
            else:
                # Enclose all elements in the target area
                elements_to_enclose = egi.area.get(context.target_area, frozenset())

            # Create new area mapping
            new_area_mapping = dict(egi.area)

            # Remove enclosed elements from their current area
            current_area_contents = new_area_mapping.get(
                context.target_area, frozenset()
            )
            new_area_mapping[context.target_area] = (
                current_area_contents - elements_to_enclose
            ) | frozenset([outer_cut_id])

            # Set up the double cut structure
            new_area_mapping[outer_cut_id] = frozenset([inner_cut_id])
            new_area_mapping[inner_cut_id] = elements_to_enclose

            # Add the new cuts to the cut set
            new_cuts = egi.Cut | {outer_cut, inner_cut}

            result_egi = _rebuild_graph(
                egi,
                cuts=new_cuts,
                area=frozendict(new_area_mapping),
            )

            return TransformationResult(
                success=True,
                result_egi=result_egi,
                error_message=None,
                changes_made={
                    "rule": "DC+",
                    "outer_cut": str(outer_cut_id),
                    "inner_cut": str(inner_cut_id),
                    "enclosed_elements": [str(e) for e in elements_to_enclose],
                },
            )

        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class DoubleCutErasureRule(FormalTransformationRule):
    """DC- (Dau §14.3): Double Cut Erasure Rule.

    Removes a pair of adjacent nested cuts, releasing their contents into the
    enclosing area.  Applicable in any polarity area (the double cut is
    semantically transparent, so its removal is always valid).

    Preconditions (Dau §14.3):
        - Exactly one cut must be selected (the outer cut).
        - That outer cut must contain exactly one element, which must itself
          be a cut (the inner cut).
        - The inner cut may contain arbitrary content.

    Result: both cuts are removed and the inner cut's contents are placed
    directly into the area that formerly contained the outer cut.
    """

    def get_rule_name(self) -> str:
        return "DC- (Double Cut Erasure)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """
        DC- requires identifying a subgraph that has a single cut enclosing
        nothing but another single cut (which may contain content).
        """
        if len(context.selected_subgraph) != 1:
            return False, "Must select exactly one cut for DC-"

        outer_cut_id = next(iter(context.selected_subgraph))

        # Verify it's actually a cut
        if not any(cut.id == outer_cut_id for cut in context.source_egi.Cut):
            return False, "Selected element is not a cut"

        # Check what the outer cut contains
        outer_cut_contents = context.source_egi.area.get(outer_cut_id, frozenset())

        if len(outer_cut_contents) != 1:
            return False, "Outer cut must contain exactly one element for DC-"

        inner_element_id = next(iter(outer_cut_contents))

        # Verify the inner element is also a cut
        if not any(cut.id == inner_element_id for cut in context.source_egi.Cut):
            return False, "Inner element must be a cut for DC-"

        # B-min: a dotted oval is not half of a double negation
        if outer_cut_id in context.source_egi.quotation:
            return False, (
                "Outer cut is a quotation area: a quotation is not a negation, "
                "so it cannot form half of a double cut"
            )
        if inner_element_id in context.source_egi.quotation:
            return False, (
                "Inner cut is a quotation area: a quotation is not a negation, "
                "so it cannot form half of a double cut"
            )
        refusal = _refuse_quotation_boundary(
            context.source_egi, context.target_area, frozenset()
        )
        if refusal:
            return False, refusal

        # Double cut pattern found - inner cut can contain any content
        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        """Apply DC- by removing the outer and inner cuts, merging contents upward.

        Args:
            context: Transformation context.  ``context.selected_subgraph``
                must be a singleton frozenset containing the outer cut's ID.

        Returns:
            TransformationResult with ``success=True`` and a new EGI in which
            the outer and inner cuts are absent and the inner cut's contents
            are placed in the parent area, or ``success=False`` on failure.
        """
        precondition_ok, error_msg = self.check_preconditions(context)
        if not precondition_ok:
            return TransformationResult(False, None, error_msg, {})

        try:
            egi = context.source_egi
            outer_cut_id = next(iter(context.selected_subgraph))
            inner_cut_id = next(iter(egi.area.get(outer_cut_id, frozenset())))

            # Remove both cuts
            new_cuts = frozenset(
                cut for cut in egi.Cut if cut.id not in {outer_cut_id, inner_cut_id}
            )

            # Get the contents of the inner cut (these will be moved up)
            inner_cut_contents = egi.area.get(inner_cut_id, frozenset())

            # Update area mapping
            new_area_mapping = dict(egi.area)

            # Find the area containing the outer cut and move inner cut contents there
            for area_id, contents in new_area_mapping.items():
                if outer_cut_id in contents:
                    # Remove outer cut and add inner cut contents to this area
                    new_contents = (
                        contents - frozenset([outer_cut_id])
                    ) | inner_cut_contents
                    new_area_mapping[area_id] = new_contents
                    break

            # Remove the cut areas
            if outer_cut_id in new_area_mapping:
                del new_area_mapping[outer_cut_id]
            if inner_cut_id in new_area_mapping:
                del new_area_mapping[inner_cut_id]

            result_egi = _rebuild_graph(
                egi,
                cuts=new_cuts,
                area=frozendict(new_area_mapping),
            )

            return TransformationResult(
                success=True,
                result_egi=result_egi,
                error_message=None,
                changes_made={
                    "rule": "DC-",
                    "outer_cut_removed": str(outer_cut_id),
                    "inner_cut_removed": str(inner_cut_id),
                },
            )

        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class InsertionRule(FormalTransformationRule):
    """INS (Dau §14.2): Insertion Rule.

    Any closed graph may be inserted into a negatively-enclosed area (odd
    nesting depth).  Logically this corresponds to weakening inside a
    negation, which is truth-preserving.

    Preconditions (Dau §14.2):
        - The target area must have negative polarity (odd nesting depth).
        - The subgraph to insert must be *closed* per Dau's definition: no
          edge in the subgraph has an endpoint outside the subgraph.

    Result: the closed subgraph (and any vertices needed to make it closed)
    is added to the negative target area.
    """

    def get_rule_name(self) -> str:
        return "INS (Insertion)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """
        INS requires a CLOSED graph to insert and a negatively-enclosed area to insert it.
        """
        if context.area_polarity != AreaPolarity.NEGATIVE:
            return (
                False,
                "Insertion only allowed in negatively-enclosed areas (odd nesting depth)",
            )

        # Verify target area exists
        if context.target_area not in context.source_egi.area:
            return False, f"Target area {context.target_area} does not exist"

        # B-min: nothing is inserted into a quotation area (mention, not use)
        refusal = _refuse_quotation_boundary(
            context.source_egi, context.target_area, frozenset()
        )
        if refusal:
            return False, refusal

        # INS inserts *new* content. Given it, nothing further is required here:
        # `insert_from_egif` parses and merges it, and it cannot be unclosed —
        # it is a whole graph, not a selection out of one.
        if getattr(context, "insertion_egif", None):
            return True, None

        # Neither content nor a selection: there is nothing to insert. Say so.
        # This used to fall through and report success on an unchanged graph.
        if not context.selected_subgraph:
            return False, "INS requires EGIF content to insert (none given)"

        # CRITICAL: Check if subgraph to insert is closed per Dau's requirement
        # Use comprehensive closure validator
        # Beta: pass context_area so vertices in ancestor areas are free
        if context.selected_subgraph:
            validator = SubgraphClosureValidator(context.source_egi)
            analysis = validator.analyze_closure(
                context.selected_subgraph, allow_expansion=True,
                context_area=context.target_area)
            
            if not analysis.is_closed:
                # Show detailed violations
                violations_desc = "\n  ".join(v.description for v in analysis.violations[:3])
                return (
                    False,
                    f"Insertion requires closed subgraph:\n  {violations_desc}",
                )
            
            # Store expanded subgraph for use in transformation
            # Note: We'll use analysis.closed_subgraph
            if hasattr(context, '__dict__'):
                context.__dict__['expanded_subgraph'] = analysis.closed_subgraph

        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        """Apply INS by adding the specified closed subgraph to the negative area.

        If ``check_preconditions`` already expanded the subgraph to its closure
        (stored on ``context.expanded_subgraph``), that expanded version is used.
        The method also supports a direct-construction path via
        ``context.insertion_edge_id`` / ``context.insertion_relation_name`` /
        ``context.insertion_vertex_sequence`` for GUI-driven single-predicate
        insertions.

        Args:
            context: Transformation context with ``target_area`` pointing to a
                negative area and ``selected_subgraph`` identifying elements to
                insert.

        Returns:
            TransformationResult with ``success=True`` and a new EGI
            containing the inserted elements, or ``success=False`` on failure.
        """
        precondition_ok, error_msg = self.check_preconditions(context)
        if not precondition_ok:
            return TransformationResult(False, None, error_msg, {})

        # Given EGIF content, defer to the canonical insertion implementation —
        # the one the interaction protocol and the Endoporeutic Game engine
        # already share (`rule_interaction.insert_from_egif`). One rule, one
        # implementation: the hand-rolled path below only ever inserted ids
        # literally prefixed "new_vertex_"/"inserted_", so every real id fell
        # through and it returned success on an unchanged graph — which is what
        # `POST /transform/apply` did with a user's EGIF (fixed 2026-09-20).
        # Imported inside the function: `rule_interaction` imports this module.
        if getattr(context, "insertion_egif", None):
            from rule_interaction import insert_from_egif

            return insert_from_egif(
                context.source_egi, context.target_area, context.insertion_egif)

        try:
            egi = context.source_egi

            # Use expanded subgraph if available (from closure validation)
            selected_elements = getattr(context, 'expanded_subgraph', context.selected_subgraph)

            # Handle insertion of subgraph elements
            new_vertices = set(egi.V)
            new_edges = set(egi.E)
            new_nu = dict(egi.nu)
            new_rel = dict(egi.rel)

            inserted_elements = set()

            # Check if we have direct insertion details (new approach)
            if hasattr(context, "insertion_edge_id"):
                # Direct edge construction approach
                new_edge_id = context.insertion_edge_id
                relation_name = context.insertion_relation_name
                vertex_sequence = context.insertion_vertex_sequence


                # Create any missing vertices first
                for vertex_id in vertex_sequence:
                    if not any(v.id == vertex_id for v in new_vertices):
                        new_vertex = Vertex(vertex_id)
                        new_vertices.add(new_vertex)
                        inserted_elements.add(vertex_id)

                # Create the new edge
                new_edge = Edge(new_edge_id)
                new_edges.add(new_edge)
                inserted_elements.add(new_edge_id)

                # Update nu mapping with the vertex sequence
                new_nu[new_edge_id] = vertex_sequence

                # Update relation mapping
                new_rel[new_edge_id] = relation_name

            else:
                # Fallback: create simple vertices for selected elements
                for element_id in context.selected_subgraph:
                    if str(element_id).startswith("new_vertex_") or str(
                        element_id
                    ).startswith("inserted_"):
                        new_vertex = Vertex(element_id)
                        new_vertices.add(new_vertex)
                        inserted_elements.add(element_id)

            # Update area mapping
            new_area_mapping = dict(egi.area)
            current_area_contents = new_area_mapping.get(
                context.target_area, frozenset()
            )
            new_area_mapping[context.target_area] = current_area_contents | frozenset(
                inserted_elements
            )

            result_egi = _rebuild_graph(
                egi,
                V=frozenset(new_vertices),
                E=frozenset(new_edges),
                nu=frozendict(new_nu),
                area=frozendict(new_area_mapping),
                rel=frozendict(new_rel),
            )

            return TransformationResult(
                success=True,
                result_egi=result_egi,
                error_message=None,
                changes_made={
                    "rule": "INS",
                    "inserted_elements": list(inserted_elements),
                    "target_area": str(context.target_area),
                },
            )

        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class ErasureRule(FormalTransformationRule):
    """ERA (Dau §14.1): Erasure Rule.

    Any closed subgraph may be erased from a positively-enclosed area (even
    nesting depth).  Logically this is weakening in a positive context, which
    is truth-preserving.

    Preconditions (Dau §14.1):
        - The target area must have positive polarity (even nesting depth,
          including the sheet of assertion at depth 0).
        - The subgraph to erase must be *closed* per Dau's definition: no
          edge in the subgraph has an endpoint outside the subgraph.
        - The selection's top elements must reside directly in the target
          area; a selected cut may be named with any of its contents
          (Def 12.10, p.132).

    Result: the selected closed subgraph (including any cuts and their
    recursive contents) is removed from the EGI.
    """

    def get_rule_name(self) -> str:
        return "ERA (Erasure)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """
        ERA requires a positively-enclosed area and a CLOSED subgraph therein to erase.
        """
        if context.area_polarity != AreaPolarity.POSITIVE:
            return (
                False,
                "Erasure only allowed in positively-enclosed areas (even nesting depth)",
            )

        # Verify target area exists
        if context.target_area not in context.source_egi.area:
            return False, f"Target area {context.target_area} does not exist"

        # Verify the selected subgraph is rooted at the target area: its top
        # elements — the selection without what its own cuts already bring
        # (Def 12.10, p.132) — must sit directly in ``target_area``. This
        # admits a cut named with any of its contents, at any depth, while
        # still rejecting a selection that reaches into an unselected cut.
        # (Until 2026-11-27 only an element DIRECTLY inside a selected cut was
        # admitted; one deeper was refused.)
        egi = context.source_egi
        selected = top_elements(egi, context.selected_subgraph)
        target_contents = egi.area.get(context.target_area, frozenset())
        if not selected.issubset(target_contents):
            return False, "Selected subgraph contains elements not in target area"

        # B-min: never inside a quotation area; the exhibit is erased whole
        # (flagged cut + quoting name together) or left alone
        refusal = _refuse_quotation_boundary(
            egi,
            context.target_area,
            selected,
            allow_whole_unit=True,
        )
        if refusal:
            return False, refusal

        # CRITICAL: Check if subgraph is closed per Dau's requirement.
        # Use comprehensive closure validator with automatic expansion.
        # Beta: pass context_area so vertices in ancestor areas are free.
        # for_erasure=True so a selected vertex pulls in every referencing
        # edge (regardless of area) — otherwise erasure would leave
        # descendant-area edges dangling. See issue #9.
        # edges_alone=True: a selected edge takes none of its vertices
        # (Def 15.2, p.163: V^(e) := V). A vertex the erasure isolates stays,
        # and is erased by its own rule — VERTEX_ERA or CONSTANT_EXISTENCE.
        if selected:
            validator = SubgraphClosureValidator(context.source_egi)
            analysis = validator.analyze_closure(
                selected, allow_expansion=True,
                context_area=context.target_area,
                for_erasure=True, edges_alone=True)

            if not analysis.is_closed:
                # Show detailed violations
                violations_desc = "\n  ".join(v.description for v in analysis.violations[:3])
                return (
                    False,
                    f"Erasure requires closed subgraph:\n  {violations_desc}",
                )

            # A vertex named without all its edges: the closure is a larger
            # move than the one named. Refused, with the closure offered in
            # the message (the author's ruling R3). A cut still brings its
            # contents.
            if analysis.enlargement:
                context.__dict__['proposed_selection'] = \
                    validator.proposed_selection(analysis)
                return False, validator.describe_enlargement(analysis, "erase")

            # Store expanded subgraph for use in transformation
            # This includes cuts with their contents automatically
            if hasattr(context, '__dict__'):
                context.__dict__['expanded_subgraph'] = analysis.closed_subgraph

            # Examination IV docket ①: the for-erasure expansion above can pull
            # the quotation apparatus (quoting name / oval / quoted ink) into
            # the erasure set from OUTSIDE the raw selection. The guard must
            # judge the set that will actually be erased, not the selection.
            # A legitimate whole-unit erasure also pulls a selected oval's own
            # interior into the closure — that interior is not "reaching into"
            # a foreign quotation, so it is excluded before re-checking.
            closed = set(analysis.closed_subgraph)
            unit_interiors = {
                elem
                for cut_id in closed
                if cut_id in egi.quotation
                for elem in egi.get_full_context(cut_id)
            }
            refusal = _refuse_quotation_boundary(
                egi,
                context.target_area,
                frozenset(closed - unit_interiors),
                allow_whole_unit=True,
            )
            if refusal:
                return False, refusal

        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        """Apply ERA by removing the closed subgraph from the positive area.

        Uses the expanded closure computed by ``check_preconditions`` (stored
        on ``context.expanded_subgraph``) to ensure all transitively required
        elements (e.g. cut interiors) are also removed.

        Args:
            context: Transformation context with ``target_area`` pointing to a
                positive area and ``selected_subgraph`` identifying elements
                to erase.

        Returns:
            TransformationResult with ``success=True`` and a new EGI with the
            erased elements absent, or ``success=False`` on failure.
        """
        precondition_ok, error_msg = self.check_preconditions(context)
        if not precondition_ok:
            return TransformationResult(False, None, error_msg, {})

        try:
            egi = context.source_egi

            # Use expanded subgraph from closure validation
            # This already includes cut contents and all necessary closure elements
            expanded_subgraph = set(getattr(context, 'expanded_subgraph', context.selected_subgraph))

            # Remove vertices and edges from the EGI
            new_vertices = frozenset(v for v in egi.V if v.id not in expanded_subgraph)
            new_edges = frozenset(e for e in egi.E if e.id not in expanded_subgraph)
            new_cuts = frozenset(c for c in egi.Cut if c.id not in expanded_subgraph)

            # Update nu mapping
            new_nu = frozendict(
                {k: v for k, v in egi.nu.items() if k not in expanded_subgraph}
            )

            # Update rel mapping
            new_rel = frozendict(
                {k: v for k, v in egi.rel.items() if k not in expanded_subgraph}
            )

            # Update area mapping
            new_area_mapping = dict(egi.area)

            # Remove elements from all areas
            for area_id, contents in new_area_mapping.items():
                new_area_mapping[area_id] = contents - expanded_subgraph

            # Remove areas for erased cuts
            for element_id in expanded_subgraph:
                if element_id in new_area_mapping:
                    del new_area_mapping[element_id]

            result_egi = _rebuild_graph(
                egi,
                V=new_vertices,
                E=new_edges,
                nu=new_nu,
                cuts=new_cuts,
                area=frozendict(new_area_mapping),
                rel=new_rel,
            )

            return TransformationResult(
                success=True,
                result_egi=result_egi,
                error_message=None,
                changes_made={
                    "rule": "ERA",
                    "erased_elements": list(context.selected_subgraph),
                    "source_area": str(context.target_area),
                },
            )

        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class IterationRule(FormalTransformationRule):
    """IT+ (Dau Def 15.2, p.162, 164): Iteration Rule.

    A subgraph in area A may be copied into any area B that is enclosed by A
    (i.e., B is a descendant of A in the cut hierarchy, or B == A).
    Logically this is conjunction introduction — adding a repeated assertion
    deeper in the graph — which is truth-preserving.

    Preconditions:
        - ``context.selected_subgraph`` must be non-empty.
        - ``context.target_area`` must exist in the EGI.
        - The selection's top elements — what is left when the contents a
          selected cut already brings are dropped (Def 12.10, p.132) — must
          stand in ONE area, the source area. Elements standing in several
          are refused: iteration copies a subgraph of one context.
        - The destination area must be enclosed by (or equal to) the source
          area.

    Result: the subgraph the selection generates is deep-copied with fresh
    UUID-based IDs and the copy is added to ``context.target_area``. That
    subgraph holds every selected element, the whole interior of each selected
    cut, and each vertex of the source area that a copied edge reaches (Def
    12.10, p.132: an edge's vertices belong to its subgraph). **Every vertex
    of it is copied** — V′ := V×{1} ∪ V0×{2} (p.164) — whether the destination
    is the source area or deeper. Until 2026-11-26 a source-area vertex was
    reused when the destination was deeper, and a vertex the selection left
    out was reused always; that join is now ``derived_rules.iterate_and_join``,
    a recorded sequence of rules.

    ``context.links`` joins the copy of a source-area vertex v to a vertex w
    already in the destination, by a fresh identity edge there (the W_v and F
    of p.164). w must be Θ-related to v.

    **Refused since R21 (the author's ruling, 2026-11-29):** an edge whose
    vertex stands in an area that ENCLOSES the source area. Def 12.10 (p.132)
    puts such an edge in no subgraph of the source area — a subgraph holds
    the vertices of its edges, each in its own context or one of its cuts —
    and until then the engine copied it hooked to that same vertex, as
    Arisbe's reading. Dau's road is to add a vertex to the ligature first
    (Def 12.14, p.137); ``derived_rules.iterate_and_join`` takes it by
    recorded steps, and the refusal names it.
    """

    def get_rule_name(self) -> str:
        return "IT+ (Iteration)"

    # What a refusal says when a copied edge hooks a line outside the source
    # area. The derived rule's name is part of the wording: it is the move to
    # make instead.
    OUTER_LINE = (
        "A selected edge hooks a line that stands outside the selection's area, so "
        "no subgraph of that area holds the edge (Dau Def 12.10, p.132) and one "
        "iteration does not copy it. Dau adds a vertex to the ligature first "
        "(Def 12.14, p.137): the derived rule ITERATE_AND_JOIN "
        "(derived_rules.iterate_and_join) performs it by recorded steps."
    )

    @staticmethod
    def hooks_an_outer_line(egi, selected, source_area) -> bool:
        """Whether an edge the selection brings — one named, or one inside a
        named cut — has a vertex that stands neither in the source area nor
        inside a named cut."""
        inside = set(SubgraphClosureValidator(egi).named_by(frozenset(selected)))
        held = inside | set(egi.area.get(source_area, frozenset()))
        return any(v not in held
                   for e in inside if e in egi.nu for v in egi.nu[e])

    # ------------------------------------------------------------------
    # Area nesting helpers
    # ------------------------------------------------------------------

    def _find_source_area(
        self, egi: RelationalGraphWithCuts, selected_subgraph: FrozenSet[ElementID]
    ) -> Optional[ElementID]:
        """The one area the selection's top elements stand in, or None when
        they stand in several (or one of them is not in the graph).

        Dau's iteration copies a subgraph of one context (Def 15.2, p.164).
        Until 2026-11-27 this returned the area holding the MOST named
        elements: for a cut named with enough of its contents that was the
        cut's own interior, and for elements standing in two areas the rule
        copied those in one of them and dropped the rest."""
        parent = {x: a for a, contents in egi.area.items() for x in contents}
        areas = {parent.get(x) for x in top_elements(egi, selected_subgraph)}
        if len(areas) != 1 or None in areas:
            return None
        return next(iter(areas))

    _SEVERAL_AREAS = (
        "IT+ copies a subgraph of one context (Dau Def 15.2, p.164): the "
        "selected elements must stand in one area, a cut bringing its contents."
    )

    def _ancestry_chain(
        self, egi: RelationalGraphWithCuts, area_id: ElementID
    ) -> List[ElementID]:
        """Return the path from the sheet down to area_id (inclusive)."""
        if area_id == egi.sheet:
            return [egi.sheet]
        chain = [area_id]
        current = area_id
        visited: Set[ElementID] = set()
        while current != egi.sheet:
            if current in visited:
                break
            visited.add(current)
            parent = next(
                (pid for pid, contents in egi.area.items() if current in contents),
                None,
            )
            if parent is None:
                break
            chain.append(parent)
            current = parent
        chain.reverse()
        return chain

    def _is_enclosed_by(
        self,
        egi: RelationalGraphWithCuts,
        candidate: ElementID,
        encloser: ElementID,
    ) -> bool:
        """Return True if candidate is enclosed within encloser (or is equal)."""
        if candidate == encloser:
            return True
        return encloser in self._ancestry_chain(egi, candidate)

    # ------------------------------------------------------------------
    # Recursive cut copy
    # ------------------------------------------------------------------

    def _copy_cut_recursive(
        self,
        egi: RelationalGraphWithCuts,
        cut_id: ElementID,
        new_vertices: Set,
        new_edges: Set,
        new_cuts: Set,
        new_nu: Dict,
        new_rel: Dict,
        new_area_mapping: Dict,
        element_mapping: Dict,
    ) -> ElementID:
        """
        Recursively copy a cut and all its contents.
        Returns the new cut's ID.  Reuses element_mapping so that vertices
        referenced by multiple edges are only duplicated once.
        """
        import uuid

        if cut_id in element_mapping:
            return element_mapping[cut_id]

        copy_cut_id = ElementID(f"c_{uuid.uuid4().hex[:8]}")
        element_mapping[cut_id] = copy_cut_id
        new_cuts.add(Cut(copy_cut_id))

        original_contents = egi.area.get(cut_id, frozenset())
        new_cut_contents: Set[ElementID] = set()

        for elem_id in original_contents:
            # Vertex?
            v_match = next((v for v in egi.V if v.id == elem_id), None)
            if v_match is not None:
                if elem_id not in element_mapping:
                    new_v_id = ElementID(f"v_{uuid.uuid4().hex[:8]}")
                    element_mapping[elem_id] = new_v_id
                    new_vertices.add(
                        Vertex(
                            id=new_v_id,
                            label=v_match.label,
                            is_generic=v_match.is_generic,
                        )
                    )
                new_cut_contents.add(element_mapping[elem_id])
                continue

            # Edge?
            e_match = next((e for e in egi.E if e.id == elem_id), None)
            if e_match is not None:
                if elem_id not in element_mapping:
                    new_e_id = ElementID(f"e_{uuid.uuid4().hex[:8]}")
                    element_mapping[elem_id] = new_e_id
                    new_edges.add(Edge(new_e_id))
                    if elem_id in egi.nu:
                        new_nu[new_e_id] = tuple(
                            element_mapping.get(vid, vid)
                            for vid in egi.nu[elem_id]
                        )
                    if elem_id in egi.rel:
                        new_rel[new_e_id] = egi.rel[elem_id]
                new_cut_contents.add(element_mapping[elem_id])
                continue

            # Nested cut?
            c_match = next((c for c in egi.Cut if c.id == elem_id), None)
            if c_match is not None:
                inner_copy_id = self._copy_cut_recursive(
                    egi=egi,
                    cut_id=elem_id,
                    new_vertices=new_vertices,
                    new_edges=new_edges,
                    new_cuts=new_cuts,
                    new_nu=new_nu,
                    new_rel=new_rel,
                    new_area_mapping=new_area_mapping,
                    element_mapping=element_mapping,
                )
                new_cut_contents.add(inner_copy_id)

        new_area_mapping[copy_cut_id] = frozenset(new_cut_contents)
        return copy_cut_id

    # ------------------------------------------------------------------
    # Preconditions and transformation
    # ------------------------------------------------------------------

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """
        IT+ requires:
        - A non-empty selected subgraph
        - A valid target (destination) area
        - The destination area must be enclosed by (or equal to) the source area
        """
        if not context.selected_subgraph:
            return False, "Must select a subgraph to iterate"

        egi = context.source_egi
        if context.target_area not in egi.area:
            return False, f"Target area {context.target_area} does not exist"

        # Use explicitly provided source_area (from interaction protocol) when
        # available.  The protocol computes this from the *original* selection
        # before closure expansion, which is the correct semantic source area.
        selected = top_elements(egi, context.selected_subgraph)
        source_area = getattr(context, 'source_area', None)
        if source_area is None:
            source_area = self._find_source_area(egi, selected)
            if source_area is None:
                return False, self._SEVERAL_AREAS
        if not self._is_enclosed_by(egi, context.target_area, source_area):
            return False, (
                f"IT+ requires the destination to be enclosed by the source area. "
                f"Source: {source_area}, Destination: {context.target_area}"
            )

        # Dau Def 15.2 (p.162, 164): the destination c must satisfy both
        # c <= ctx(G0) *and* c ∉ Cut0 — a cut being copied may not receive the
        # copy. Without the second half, iterating the inner cut of ~[ ~[ ] ]
        # into itself gives ~[ ~[ ~[ ] ] ]: true becomes false.
        expanded = set(selected)
        stack = list(expanded)
        while stack:
            element = stack.pop()
            for nested in egi.area.get(element, frozenset()):
                if nested not in expanded:
                    expanded.add(nested)
                    stack.append(nested)
        if context.target_area in expanded:
            return False, (
                f"IT+ may not copy into the selection's own cut "
                f"(Dau Def 15.2, p.164: c ∉ Cut₀). Destination "
                f"{context.target_area} lies inside the selected subgraph."
            )

        if self.hooks_an_outer_line(egi, selected, source_area):
            return False, self.OUTER_LINE

        # B-min: never into a quotation area; iterating the quotation
        # apparatus (even as a whole unit, even enclosed in a selected plain
        # cut) is a named limit — the copy paths would degrade the exhibit.
        # The guard judges what will be COPIED, not only what is named: an
        # edge brings each source-area vertex it reaches (Def 12.10), so an
        # edge on a quoting name, named alone, would copy the name without
        # its oval. Found 2026-11-26: since IT+ began copying every vertex
        # (Phase 3 item 3) the engine's own way did exactly that, and the
        # protocol hid it only by widening the selection first.
        refusal = _refuse_quotation_boundary(
            egi,
            context.target_area,
            frozenset(selected)
            | self._top_vertices(egi, selected, source_area),
            allow_whole_unit=False,
            deep=True,
        )
        if refusal:
            return False, refusal

        links = tuple(getattr(context, "links", ()) or ())
        if links:
            from ligature_manipulation_rules import _theta

            top_vertices = self._top_vertices(egi, selected, source_area)
            if len(set(links)) != len(links):
                return False, "IT+ names a link twice"
            for v, w in links:
                if v not in top_vertices:
                    return False, (
                        f"IT+ can link only the copy of a vertex of the iterated "
                        f"subgraph in its own area; {v} is not one "
                        f"(Dau Def 15.2, p.164: v ∈ W0)"
                    )
                if w not in egi.area.get(context.target_area, frozenset()) or not any(
                    x.id == w for x in egi.V
                ):
                    return False, (
                        f"IT+ can link a copy only to a vertex in the destination "
                        f"area; {w} is not one (Dau Def 15.2, p.164: w ∈ area(c))"
                    )
                if not _theta(egi, w, v):
                    return False, (
                        f"IT+ can link a copy only to a vertex Θ-related to its "
                        f"original; {w} and {v} are not "
                        f"(Dau Def 15.1, p.161; Def 15.2, p.164)"
                    )

        return True, None

    def _top_vertices(
        self,
        egi: RelationalGraphWithCuts,
        selected_subgraph: FrozenSet[ElementID],
        source_area: ElementID,
    ) -> Set[ElementID]:
        """The vertices of the generated subgraph that stand directly in the
        source area: those selected, and those a copied edge reaches (Def
        12.10, p.132: V_e ⊆ V′ for every edge of a subgraph)."""
        source_direct = egi.area.get(source_area, frozenset())
        vertex_ids = {v.id for v in egi.V}
        copied = set(selected_subgraph & source_direct)
        stack = list(copied)
        while stack:
            for nested in egi.area.get(stack.pop(), frozenset()):
                if nested not in copied:
                    copied.add(nested)
                    stack.append(nested)
        reached = {
            v for e in copied if e in egi.nu for v in egi.nu[e] if v in source_direct
        }
        return {x for x in copied & source_direct if x in vertex_ids} | reached

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        """Apply IT+ by deep-copying the selected subgraph into the target area.

        Only top-level elements (directly in the source area) are iterated;
        elements nested inside selected cuts are handled recursively by
        ``_copy_cut_recursive``.  All copied elements receive fresh
        UUID-based IDs so the originals are not disturbed.

        Args:
            context: Transformation context.  ``context.selected_subgraph``
                identifies elements in the source area; ``context.target_area``
                is the destination (must be enclosed by the source area).

        Returns:
            TransformationResult with ``success=True`` and a new EGI
            containing the copied elements in ``target_area``, or
            ``success=False`` on failure.
        """
        import uuid

        precondition_ok, error_msg = self.check_preconditions(context)
        if not precondition_ok:
            return TransformationResult(False, None, error_msg, {})

        try:
            egi = context.source_egi
            selected = top_elements(egi, context.selected_subgraph)
            source_area = getattr(context, 'source_area', None)
            if source_area is None:
                source_area = self._find_source_area(egi, selected)

            new_vertices: Set = set(egi.V)
            new_edges: Set = set(egi.E)
            new_cuts: Set = set(egi.Cut)
            new_nu: Dict = dict(egi.nu)
            new_rel: Dict = dict(egi.rel)
            new_area_mapping: Dict = dict(egi.area)
            element_mapping: Dict = {}

            # Only copy elements that are DIRECTLY in the source area
            # (elements inside selected cuts are handled recursively)
            source_direct = egi.area.get(source_area, frozenset())
            top_level_copies: Set[ElementID] = set()

            # Every vertex of the generated subgraph that stands in the source
            # area is copied, and copied first, so each copied edge — at the
            # top or inside a copied cut — finds its vertex's copy in
            # ``element_mapping`` (Def 15.2, p.164: V′ := V×{1} ∪ V0×{2}).
            by_id = {v.id: v for v in egi.V}
            for elem_id in sorted(
                self._top_vertices(egi, selected, source_area)
            ):
                v_match = by_id[elem_id]
                new_v_id = ElementID(f"v_{uuid.uuid4().hex[:8]}")
                element_mapping[elem_id] = new_v_id
                new_vertices.add(
                    Vertex(
                        id=new_v_id,
                        label=v_match.label,
                        is_generic=v_match.is_generic,
                    )
                )
                top_level_copies.add(new_v_id)

            for elem_id in selected & source_direct:
                if elem_id in by_id:
                    continue                      # copied above

                # Edge?
                e_match = next((e for e in egi.E if e.id == elem_id), None)
                if e_match is not None:
                    new_e_id = ElementID(f"e_{uuid.uuid4().hex[:8]}")
                    element_mapping[elem_id] = new_e_id
                    new_edges.add(Edge(new_e_id))
                    top_level_copies.add(new_e_id)
                    if elem_id in egi.nu:
                        new_nu[new_e_id] = tuple(
                            element_mapping.get(vid, vid)
                            for vid in egi.nu[elem_id]
                        )
                    if elem_id in egi.rel:
                        new_rel[new_e_id] = egi.rel[elem_id]
                    continue

                # Cut?
                c_match = next((c for c in egi.Cut if c.id == elem_id), None)
                if c_match is not None:
                    copy_cut_id = self._copy_cut_recursive(
                        egi=egi,
                        cut_id=elem_id,
                        new_vertices=new_vertices,
                        new_edges=new_edges,
                        new_cuts=new_cuts,
                        new_nu=new_nu,
                        new_rel=new_rel,
                        new_area_mapping=new_area_mapping,
                        element_mapping=element_mapping,
                    )
                    top_level_copies.add(copy_cut_id)

            # Fix up edge nu mappings now that element_mapping is complete
            # (edges copied before their referenced vertices were mapped)
            for orig_e_id, copy_e_id in list(element_mapping.items()):
                if any(copy_e_id == e.id for e in new_edges) and orig_e_id in egi.nu:
                    new_nu[copy_e_id] = tuple(
                        element_mapping.get(vid, vid) for vid in egi.nu[orig_e_id]
                    )

            # Dau's F (p.164): a fresh identity edge from the copy of v to w,
            # in the destination — ν′(e_v,w) = ((v, 2), (w, 1)). Until
            # 2026-11-29 it ran from w to the copy, as the version of 13
            # September 2006 has it; the author ruled the 2008 text (R20).
            link_ids = []
            for n, (v, w) in enumerate(getattr(context, "links", ()) or ()):
                link_id = ElementID(f"e_{uuid.uuid4().hex[:8]}")
                new_edges.add(Edge(link_id))
                new_nu[link_id] = (element_mapping[v], w)
                new_rel[link_id] = "="
                top_level_copies.add(link_id)
                link_ids.append(link_id)

            # Add top-level copies to the destination area
            dest_contents = new_area_mapping.get(context.target_area, frozenset())
            new_area_mapping[context.target_area] = (
                dest_contents | frozenset(top_level_copies)
            )

            # Sort-preservation: a copied line carries its second-order sort
            # (a pure mention-by-name vertex may be iterated; the quotation
            # apparatus itself is refused by preconditions)
            new_sort = dict(egi.sort)
            for orig_id, copy_id in element_mapping.items():
                if copy_id != orig_id and orig_id in egi.sort:
                    new_sort[copy_id] = egi.sort[orig_id]

            result_egi = _rebuild_graph(
                egi,
                V=frozenset(new_vertices),
                E=frozenset(new_edges),
                nu=frozendict(new_nu),
                cuts=frozenset(new_cuts),
                area=frozendict(new_area_mapping),
                rel=frozendict(new_rel),
                sort=frozendict(new_sort),
            )

            return TransformationResult(
                success=True,
                result_egi=result_egi,
                error_message=None,
                changes_made={
                    "rule": "IT+",
                    "copied_elements": [str(v) for v in top_level_copies],
                    "target_area": str(context.target_area),
                    "element_mapping": {
                        str(k): str(v) for k, v in element_mapping.items()
                    },
                    "links": [str(x) for x in link_ids],
                },
            )

        except Exception as e:
            return TransformationResult(False, None, str(e), {})


def _theta_in(egi, w, v) -> bool:
    """wΘv in ``egi`` (Def 15.1, p.161); nothing is Θ-related to no vertex."""
    if v is None:
        return False
    from ligature_manipulation_rules import _theta

    return _theta(egi, w, v)


class DeiterationRule(FormalTransformationRule):
    """IT- (Dau §14.4): Deiteration Rule.

    The inverse of Iteration: a subgraph may be erased from an area if an
    isomorphic copy of it exists in the same area or in any enclosing area
    (i.e., the subgraph could have been placed there by IT+).  Logically this
    removes a redundant repeated assertion, preserving truth.  The same area
    is searched since 2026-11-27 (Dau Def 15.2, p.162, 164: iteration copies
    into any c <= ctx(G0), c = ctx(G0) included); the original shares no
    element with the candidate.

    **The candidate is what ONE iteration inserts (the author's ruling R13,
    2026-11-28).** Iteration copies every vertex of the subgraph (p.164), so
    a candidate edge hooked onto the very line its original stands on, in the
    original's own area, is refused: that is the inverse of iterate, link and
    merge, and ``derived_rules.deiterate_joined`` performs it by recorded
    steps. **Since R21 (2026-11-29) the same holds for a line standing in an
    area that ENCLOSES the original's:** no subgraph holds an edge without
    its vertices (Def 12.10, p.132), so no iteration inserted an edge hooked
    there, and ``deiterate_joined`` takes that candidate too, adding a vertex
    to the ligature first (Def 12.14, p.137). The candidate may hold the identity edges
    iteration itself adds — each from a vertex w already in the candidate's
    area to the copy of v, with wΘv (p.164) — which are erased with it; until
    then the engine could not undo its own linked IT+.

    Polarity: IT- may be applied in any polarity area (unlike ERA, which is
    positive-only).

    Preconditions (Dau §14.4):
        - ``context.selected_subgraph`` must be non-empty.
        - A structurally isomorphic copy of the subgraph must exist in the
          target area or in an enclosing area (the "nest of cuts").
          Structural identity is checked via ``IsomorphismValidator``.
          The subgraph is the selection with the WHOLE contents of every
          cut in it (Def 12.10, p.132), however much of them is named.

    Result: the selected subgraph is erased, delegating to ``ErasureRule``
    with the polarity constraint overridden.
    """

    def get_rule_name(self) -> str:
        return "IT- (Deiteration)"

    def is_valid(
        self, egi: RelationalGraphWithCuts, selected_subgraph: FrozenSet[ElementID]
    ) -> bool:
        """Check if deiteration is valid for the selected subgraph."""
        # Create a transformation context for validation
        context = TransformationContext(
            source_egi=egi,
            target_area="sheet",  # Default to sheet area
            selected_subgraph=selected_subgraph,
            area_polarity=AreaPolarity.POSITIVE,
            nesting_depth=0,
        )

        is_valid, _ = self.check_preconditions(context)
        return is_valid

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """
        IT- requires a selected subgraph to delete if there is an identical
        subgraph in the same or any enclosing area.
        """
        if not context.selected_subgraph:
            return False, "Must select a subgraph to deiterate"

        # B-min: deiterating quotation apparatus is a named limit; quoted ink
        # never counts as a repeated assertion (mention, not use)
        refusal = _refuse_quotation_boundary(
            context.source_egi,
            context.target_area,
            context.selected_subgraph,
            allow_whole_unit=False,
            deep=True,
        )
        if refusal:
            return False, refusal

        # Use the sophisticated isomorphism engine for proper Dau compliance
        return self._check_deiteration_with_isomorphism_engine(context)

    def _check_deiteration_with_isomorphism_engine(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """Check deiteration validity: a structural match in the nest of cuts
        that is also a *copy*.

        Dau Def 15.2 (p.164): iteration copies G0's own vertices (V0 × {2}) and
        reaches a vertex outside the copy only through an identity edge
        e_{v,w} with wΘv — the same line. So a candidate whose edge hooks an
        outside vertex is a copy only if the original hooks *that very vertex*
        at that position. The isomorphism engine matches structure alone, which
        is why the engine deiterated non-copies: `*x *y (P x) ~[ (P y) ]` and,
        with names, `(Q "a") (Q "b") ~[ (P "b") ] ~[ ~[ (P "a") ] ]`.
        """
        egi = context.source_egi
        # The candidate is the selection WITH the whole contents of every cut
        # in it (Def 12.10, p.132): a cut is a copy only if everything in it
        # is. Until 2026-11-27 the match ran over the elements named, so the
        # engine's own way refused a cut named alone and, given a cut with
        # part of its contents, matched the part and erased the whole.
        selected = frozenset(
            SubgraphClosureValidator(egi).named_by(context.selected_subgraph))
        here = egi.area.get(context.target_area, frozenset())
        if any(x not in here
               for x in top_elements(egi, context.selected_subgraph)):
            return False, (
                "IT- erases a subgraph of one context (Dau Def 15.2, p.164): the "
                "candidate does not stand in the area named for it.")
        if self.find_originals(egi, selected, context.target_area):
            return True, None
        return False, self.why_no_original(egi, selected, context.target_area)

    # What a refusal says when the candidate is a copy only in the joined
    # form. The derived rule's name is part of the wording: it is the move to
    # make instead.
    JOINED = (
        "The candidate hooks a line it does not hold. One iteration copies every "
        "vertex of its subgraph (Dau Def 15.2, p.164), and a subgraph holds the "
        "vertices of its edges (Def 12.10, p.132), so this is not one deiteration "
        "but the inverse of iterate, link and merge: the derived rule "
        "DEITERATE_JOINED (derived_rules.deiterate_joined) performs it by recorded "
        "steps, adding a vertex to the ligature where the line stands further out "
        "(Def 12.14, p.137)."
    )

    def why_no_original(self, egi, selected, area) -> str:
        """The refusal for a candidate ``find_originals`` finds nothing for."""
        if self.find_originals(egi, selected, area, joined=True):
            return self.JOINED
        validator = IsomorphismValidator()
        if not validator.engine.find_isomorphic_subgraphs(
                egi, selected, self._get_nesting_hierarchy(egi, area), disjoint=True):
            return "No structurally identical subgraph found in nest of cuts"
        return (
            "No isomorphic original found whose edges reach the same lines: a copy "
            "hooks an outside vertex only along that same line (Dau Def 15.2, p.164)"
        )

    _LINK_READINGS = 6

    def find_originals(self, egi, selected, area, *, joined: bool = False):
        """The originals ``selected`` — standing in ``area``, every cut's
        whole contents included — is a copy of: ``(source area, image,
        mapping, links)`` each.

        The candidate's own area is searched, then each area enclosing it. An
        original shares no element with the candidate, which is left out of
        what is searched. ``links`` are the candidate's identity edges read as
        the ones iteration adds (Def 15.2, p.164: from w ∈ area(c) to the copy
        of v, wΘv); the rest of the candidate is matched to the original.

        ``joined=True`` is the wider question ``deiterate_joined`` and the
        refusal's wording ask: also the originals whose edges hook the very
        line the candidate's hook — a line the candidate does not hold, in the
        original's own area (R13) or in one enclosing it (R21)."""
        selected = frozenset(selected)
        search_areas = self._get_nesting_hierarchy(egi, area)
        shaped = self._link_shaped(egi, selected, area)
        before = self._without(egi, selected) if shaped else None
        engine = IsomorphismValidator().engine
        out = []
        # An identity edge shaped like a link may also be an ordinary edge of
        # the copy, so each reading is tried, the one with the most links
        # first. Past ``_LINK_READINGS`` such edges only the two plain readings
        # are — all of them links, or none — so the search stays bounded.
        sizes = (range(len(shaped), -1, -1) if len(shaped) <= self._LINK_READINGS
                 else (len(shaped), 0))
        for n in sizes:
            for links in combinations(shaped, n):
                body = selected - frozenset(links)
                for source_area, image, mapping in engine.find_isomorphic_subgraphs(
                        egi, body, search_areas, disjoint=True):
                    if frozenset(image) & selected:
                        continue
                    if not self._match_is_a_copy(egi, body, mapping, joined=joined):
                        continue
                    if all(_theta_in(before, egi.nu[e][1],
                                     mapping.vertex_mapping.get(egi.nu[e][0]))
                           for e in links):
                        out.append((source_area, image, mapping, links))
        return out

    @staticmethod
    def _link_shaped(egi, selected, area) -> List[ElementID]:
        """Identity edges of the candidate that may be iteration's own links:
        directly in ``area``, ν(e) = (v′, w), v′ in the candidate and w
        outside it, both standing in ``area`` (Def 15.2, p.164)."""
        vertices = {v.id for v in egi.V}
        here = egi.area.get(area, frozenset())
        return sorted(
            e for e in selected
            if e in egi.nu and egi.rel.get(e) == "=" and len(egi.nu[e]) == 2
            and e in here
            and egi.nu[e][1] in vertices and egi.nu[e][1] not in selected
            and egi.nu[e][0] in selected and egi.nu[e][0] != egi.nu[e][1]
            and egi.nu[e][0] in here and egi.nu[e][1] in here)

    @staticmethod
    def _without(egi, elements):
        """``egi`` with ``elements`` taken out: the graph a candidate's
        iteration would have been applied to."""
        gone = set(elements)
        return _rebuild_graph(
            egi,
            V=frozenset(v for v in egi.V if v.id not in gone),
            E=frozenset(e for e in egi.E if e.id not in gone),
            nu=frozendict({e: s for e, s in egi.nu.items() if e not in gone}),
            cuts=frozenset(c for c in egi.Cut if c.id not in gone),
            area=frozendict({k: frozenset(x for x in v if x not in gone)
                             for k, v in egi.area.items() if k not in gone}),
            rel=frozendict({e: r for e, r in egi.rel.items() if e not in gone}),
        )

    def _match_is_a_copy(self, egi, selected, mapping, joined: bool = False) -> bool:
        """Every edge of the candidate must reach, at each position, the image
        of a selected vertex: the copy holds a copy of every vertex of its
        subgraph (Def 15.2, p.164) and the subgraph holds its edges' vertices
        (Def 12.10, p.132; R13 and R21). ``joined`` also passes a position
        where candidate and original hook the very same outside vertex — the
        form ``deiterate_joined`` takes apart."""
        for edge_id in selected:
            if edge_id not in egi.nu:
                continue
            source_edge = mapping.edge_mapping.get(edge_id)
            if source_edge is None or source_edge not in egi.nu:
                return False
            copy_args, source_args = egi.nu[edge_id], egi.nu[source_edge]
            if len(copy_args) != len(source_args):
                return False
            for position, vertex_id in enumerate(copy_args):
                if vertex_id in selected:
                    if mapping.vertex_mapping.get(vertex_id) != source_args[position]:
                        return False
                elif not joined or source_args[position] != vertex_id:
                    return False
        return True

    def _basic_deiteration_validation(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """Basic deiteration validation fallback when isomorphism engine unavailable."""
        egi = context.source_egi
        selected_subgraph = context.selected_subgraph
        target_area = context.target_area

        # Build nesting hierarchy (nest of cuts) from target area to sheet
        nesting_hierarchy = self._get_nesting_hierarchy(egi, target_area)

        # Search for structurally identical subgraph in nesting hierarchy
        for search_area in nesting_hierarchy:
            # Skip target area itself (can't deiterate against self)
            if search_area == target_area:
                continue

            # Check if this area contains a structurally identical subgraph
            if self._contains_identical_subgraph(
                egi, selected_subgraph, search_area, target_area
            ):
                return True, None

        return (
            False,
            "No structurally identical subgraph found in nest of cuts that could have been iteration source",
        )

    def _get_nesting_hierarchy(
        self, egi: RelationalGraphWithCuts, target_area: ElementID
    ) -> List[ElementID]:
        """Get ordered list of areas from target_area up to sheet (nest of cuts)."""
        hierarchy = [target_area]
        current_area = target_area

        # Walk up the nesting chain to sheet
        while current_area != egi.sheet:
            # Find which area contains current_area
            parent_area = None
            for area_id, contents in egi.area.items():
                if current_area in contents:
                    parent_area = area_id
                    break

            if parent_area is None:
                break

            hierarchy.append(parent_area)
            current_area = parent_area

        return hierarchy

    def _contains_identical_subgraph(
        self,
        egi: RelationalGraphWithCuts,
        selected_subgraph: FrozenSet[ElementID],
        search_area: ElementID,
        target_area: ElementID,
    ) -> bool:
        """Check if search_area contains a structurally identical subgraph to selected_subgraph."""

        area_contents = egi.area.get(search_area, frozenset())

        # For complete structural identity, we need to find a mapping from selected_subgraph
        # elements to area_contents elements that preserves all structural relationships

        # Generate all possible mappings of selected elements to area elements
        selected_elements = list(selected_subgraph)
        area_elements = list(area_contents)

        # Try all possible mappings of selected elements to area elements
        from itertools import permutations

        for mapping_elements in permutations(area_elements, len(selected_elements)):
            mapping = dict(zip(selected_elements, mapping_elements))

            if self._is_valid_structural_mapping(
                egi, selected_subgraph, mapping, search_area
            ):
                return True

        return False

    def _is_valid_structural_mapping(
        self,
        egi: RelationalGraphWithCuts,
        selected_subgraph: FrozenSet[ElementID],
        mapping: Dict[ElementID, ElementID],
        search_area: ElementID,
    ) -> bool:
        """Check if mapping preserves all structural relationships per Dau's isomorphism requirements."""

        # Verify all mapped elements are actually in the search area
        for mapped_element in mapping.values():
            if mapped_element not in egi.area.get(search_area, frozenset()):
                return False

        # Check structural preservation for each element type
        for original_id, mapped_id in mapping.items():

            # Vertex structural identity
            if self._is_vertex(egi, original_id):
                if not self._is_vertex(egi, mapped_id):
                    return False

                orig_vertex = self._get_vertex(egi, original_id)
                mapped_vertex = self._get_vertex(egi, mapped_id)

                # Must have identical properties (incl. second-order sort —
                # a sorted line never matches an unsorted twin)
                if (
                    orig_vertex.label != mapped_vertex.label
                    or orig_vertex.is_generic != mapped_vertex.is_generic
                    or egi.sort.get(original_id) != egi.sort.get(mapped_id)
                ):
                    return False

            # Edge structural identity
            elif self._is_edge(egi, original_id):
                if not self._is_edge(egi, mapped_id):
                    return False

                # Must have same relation name (κ mapping)
                orig_relation = egi.rel.get(original_id, "")
                mapped_relation = egi.rel.get(mapped_id, "")
                if orig_relation != mapped_relation:
                    return False

                # Must have structurally equivalent vertex sequences (ν mapping)
                orig_sequence = egi.nu.get(original_id, ())
                mapped_sequence = egi.nu.get(mapped_id, ())

                if not self._sequences_structurally_equivalent(
                    orig_sequence, mapped_sequence, mapping
                ):
                    return False

            # Cut structural identity
            elif self._is_cut(egi, original_id):
                if not self._is_cut(egi, mapped_id):
                    return False

                # A quotation area never matches a negation (B-min)
                if (original_id in egi.quotation) != (mapped_id in egi.quotation):
                    return False

                # Cut contents must be structurally equivalent
                orig_contents = egi.area.get(original_id, frozenset())
                mapped_contents = egi.area.get(mapped_id, frozenset())

                if not self._cut_contents_structurally_equivalent(
                    orig_contents, mapped_contents, mapping
                ):
                    return False

        return True

    def _is_vertex(self, egi: RelationalGraphWithCuts, element_id: ElementID) -> bool:
        """Check if element is a vertex."""
        return any(v.id == element_id for v in egi.V)

    def _is_edge(self, egi: RelationalGraphWithCuts, element_id: ElementID) -> bool:
        """Check if element is an edge."""
        return any(e.id == element_id for e in egi.E)

    def _is_cut(self, egi: RelationalGraphWithCuts, element_id: ElementID) -> bool:
        """Check if element is a cut."""
        return any(c.id == element_id for c in egi.Cut)

    def _get_vertex(
        self, egi: RelationalGraphWithCuts, element_id: ElementID
    ) -> Vertex:
        """Get vertex by ID."""
        for v in egi.V:
            if v.id == element_id:
                return v
        raise ValueError(f"Vertex {element_id} not found")

    def _get_edge(self, egi: RelationalGraphWithCuts, element_id: ElementID) -> Edge:
        """Get edge by ID."""
        for e in egi.E:
            if e.id == element_id:
                return e
        raise ValueError(f"Edge {element_id} not found")

    def _get_cut(self, egi: RelationalGraphWithCuts, element_id: ElementID) -> Cut:
        """Get cut by ID."""
        for c in egi.Cut:
            if c.id == element_id:
                return c
        raise ValueError(f"Cut {element_id} not found")

    def _sequences_structurally_equivalent(
        self,
        seq1: Tuple[ElementID, ...],
        seq2: Tuple[ElementID, ...],
        mapping: Dict[ElementID, ElementID],
    ) -> bool:
        """Check if vertex sequences are structurally equivalent under mapping."""
        if len(seq1) != len(seq2):
            return False

        for i, (orig_vertex_id, mapped_vertex_id) in enumerate(zip(seq1, seq2)):
            # If original vertex is in our mapping, check if it maps correctly
            if orig_vertex_id in mapping:
                if mapping[orig_vertex_id] != mapped_vertex_id:
                    return False
            # If not in mapping, vertices should be identical
            elif orig_vertex_id != mapped_vertex_id:
                return False

        return True

    def _cut_contents_structurally_equivalent(
        self,
        contents1: FrozenSet[ElementID],
        contents2: FrozenSet[ElementID],
        mapping: Dict[ElementID, ElementID],
    ) -> bool:
        """Check if cut contents are structurally equivalent under mapping."""
        if len(contents1) != len(contents2):
            return False

        # All elements in contents1 should map to elements in contents2
        mapped_contents1 = set()
        for element_id in contents1:
            if element_id in mapping:
                mapped_contents1.add(mapping[element_id])
            else:
                mapped_contents1.add(element_id)

        return mapped_contents1 == set(contents2)

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        """Apply IT- by erasing the selected (iterated) subgraph.

        Delegates to ``ErasureRule`` with the polarity constraint overridden to
        POSITIVE so the erasure logic can proceed regardless of the actual
        polarity of the target area.

        Args:
            context: Transformation context identifying the subgraph to remove.

        Returns:
            TransformationResult with ``success=True`` and the updated EGI
            (``changes_made["rule"]`` is rewritten from "ERA" to "IT-"), or
            ``success=False`` if preconditions fail or erasure fails.
        """
        precondition_ok, error_msg = self.check_preconditions(context)
        if not precondition_ok:
            return TransformationResult(False, None, error_msg, {})

        try:
            # This is essentially the same as erasure for the simplified implementation
            erasure_rule = ErasureRule()

            # Create a context for erasure (IT- can work in any polarity)
            erasure_context = TransformationContext(
                source_egi=context.source_egi,
                target_area=context.target_area,
                selected_subgraph=context.selected_subgraph,
                area_polarity=AreaPolarity.POSITIVE,  # Override polarity check
                nesting_depth=context.nesting_depth,
            )

            result = erasure_rule.apply_transformation(erasure_context)

            if result.success:
                result.changes_made["rule"] = "IT-"
                result.changes_made["deiterated_elements"] = result.changes_made.pop(
                    "erased_elements", []
                )

            return result

        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class HeavyDotInsertionRule(FormalTransformationRule):
    """Dau Def 15.2, inserting a vertex (p.162, 163): "An isolated vertex may
    be inserted in arbitrary contexts." The vertex is generic, has no edge and
    stands in the target area. An equivalence, and not an insertion in the
    one-way sense of INS: a heavy dot alone says that something exists.

    Until 2026-11-27 this refused every positive context, the sheet included
    (the calculus suite's ``heavy-dot-negative-only``), and gave every vertex
    it inserted the id ``heavy_dot_vertex``, so a second insertion into the
    same area reported success and added nothing. Erasing the vertex is
    ``VertexErasureRule``."""

    def get_rule_name(self) -> str:
        return "HEAVY_DOT (Heavy Dot Insertion)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        """Any context of the graph, by Dau; not a quotation area, by B-min."""
        # Verify target area exists
        if context.target_area not in context.source_egi.area:
            return False, f"Target area {context.target_area} does not exist"

        # B-min: not into a quotation area
        refusal = _refuse_quotation_boundary(
            context.source_egi, context.target_area, frozenset()
        )
        if refusal:
            return False, refusal

        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        """Add one fresh generic vertex to the target area."""
        precondition_ok, error_msg = self.check_preconditions(context)
        if not precondition_ok:
            return TransformationResult(False, None, error_msg, {})

        try:
            egi = context.source_egi

            # Create a new vertex (heavy dot)
            heavy_dot_id = _fresh_id(egi, "heavy_dot_vertex")
            heavy_dot_vertex = Vertex(heavy_dot_id)

            # Add vertex to EGI
            new_vertices = egi.V | {heavy_dot_vertex}

            # Update area mapping
            new_area_mapping = dict(egi.area)
            current_area_contents = new_area_mapping.get(
                context.target_area, frozenset()
            )
            new_area_mapping[context.target_area] = current_area_contents | frozenset(
                [heavy_dot_id]
            )

            result_egi = _rebuild_graph(
                egi,
                V=new_vertices,
                area=frozendict(new_area_mapping),
            )

            return TransformationResult(
                success=True,
                result_egi=result_egi,
                error_message=None,
                changes_made={
                    "rule": "HEAVY_DOT",
                    "inserted_vertex": str(heavy_dot_id),
                    "target_area": str(context.target_area),
                },
            )

        except Exception as e:
            return TransformationResult(False, None, str(e), {})


def _fresh_id(egi: RelationalGraphWithCuts, stem: str) -> ElementID:
    """An element id not yet in ``egi``, chosen by the graph and nothing else:
    ``stem_0``, ``stem_1``, … — so one move on one graph always mints one id."""
    taken = {v.id for v in egi.V} | {e.id for e in egi.E} | {c.id for c in egi.Cut}
    n = 0
    while f"{stem}_{n}" in taken:
        n += 1
    return ElementID(f"{stem}_{n}")


def _selected_vertex(
    egi: RelationalGraphWithCuts, selection: FrozenSet[ElementID]
) -> Optional[Vertex]:
    """The one vertex a selection names, or None when it names anything else."""
    if len(selection) != 1:
        return None
    (only,) = selection
    return next((v for v in egi.V if v.id == only), None)


def _edges_on(egi: RelationalGraphWithCuts, vertex_id: ElementID) -> List[ElementID]:
    return sorted(e for e, ends in egi.nu.items() if vertex_id in ends)


def _is_constant(vertex: Vertex) -> bool:
    return not vertex.is_generic and bool(vertex.label)


def _without_isolated_vertex(
    egi: RelationalGraphWithCuts, vertex: Vertex
) -> RelationalGraphWithCuts:
    return _rebuild_graph(
        egi,
        V=frozenset(v for v in egi.V if v.id != vertex.id),
        area=frozendict(
            {k: frozenset(x for x in contents if x != vertex.id)
             for k, contents in egi.area.items()}
        ),
    )


class VertexErasureRule(FormalTransformationRule):
    """Dau Def 15.2, erasing a vertex (p.162, 163): "An isolated vertex may be
    erased from arbitrary contexts." An equivalence, with no polarity
    condition — unlike ERA, which is the positive-context rule and was this
    engine's only way to erase a vertex until 2026-11-26.

    The vertex named is the whole move. One with edges is refused, and the
    refusal says which edges stand in the way: erasing them is ERA's business
    (a positive context) and is a separate step. A constant vertex is refused
    too and sent to CONSTANT_EXISTENCE, the rule Def 24.10 (p.269) gives for
    a vertex "with ρ(v) = C"."""

    def get_rule_name(self) -> str:
        return "VERTEX_ERA (Erasing an isolated vertex)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        egi = context.source_egi
        vertex = _selected_vertex(egi, context.selected_subgraph)
        if vertex is None:
            return False, "Vertex erasure names exactly one vertex"
        if _is_constant(vertex):
            return False, (
                f"{vertex.id} carries the constant {vertex.label!r}: it is erased "
                "by CONSTANT_EXISTENCE (Def 24.10, p.269), not by the vertex rule"
            )
        edges = _edges_on(egi, vertex.id)
        if edges:
            return False, (
                f"{vertex.id} is not isolated: erase its edges first "
                f"({', '.join(edges)})"
            )
        refusal = _refuse_quotation_boundary(
            egi, egi.get_context(vertex.id), context.selected_subgraph
        )
        if refusal:
            return False, refusal
        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        ok, error_msg = self.check_preconditions(context)
        if not ok:
            return TransformationResult(False, None, error_msg, {})
        try:
            vertex = _selected_vertex(context.source_egi, context.selected_subgraph)
            return TransformationResult(
                True,
                _without_isolated_vertex(context.source_egi, vertex),
                None,
                {"rule": "VERTEX_ERA", "erased_vertex": str(vertex.id)},
            )
        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class ConstantExistenceRule(FormalTransformationRule):
    """Dau Def 24.10, Existence of Constants Rule (p.269): "Let C be a
    constant name. In each context c, we may add a fresh vertex v with
    ρ(v) = C. Vice versa, if v is an isolated vertex with ρ(v) = C v may be
    erased from c." An equivalence in any context: a name always denotes.

    One rule, two directions, told apart by what is named. A selected vertex
    is the erasure. Nothing selected is the insertion, into ``target_area``,
    of the constant whose bare name arrives as ``insertion_egif`` — the
    engine's one channel for a rule's content; EGIF itself cannot write an
    isolated constant."""

    def get_rule_name(self) -> str:
        return "CONSTANT_EXISTENCE (Existence of Constants)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        egi = context.source_egi
        if context.selected_subgraph:
            vertex = _selected_vertex(egi, context.selected_subgraph)
            if vertex is None:
                return False, "Erasing a constant names exactly one vertex"
            if not _is_constant(vertex):
                return False, (
                    f"{vertex.id} carries no constant: a generic vertex is "
                    "erased by VERTEX_ERA (Def 15.2, p.163)"
                )
            edges = _edges_on(egi, vertex.id)
            if edges:
                return False, (
                    f"{vertex.id} is not isolated: erase its edges first "
                    f"({', '.join(edges)})"
                )
            area = egi.get_context(vertex.id)
        else:
            if not context.insertion_egif or not context.insertion_egif.strip():
                return False, "Inserting a constant names the constant"
            area = context.target_area
            if area != egi.sheet and area not in {c.id for c in egi.Cut}:
                return False, f"Target area {area} does not exist"
        refusal = _refuse_quotation_boundary(egi, area, context.selected_subgraph)
        if refusal:
            return False, refusal
        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        ok, error_msg = self.check_preconditions(context)
        if not ok:
            return TransformationResult(False, None, error_msg, {})
        try:
            egi = context.source_egi
            if context.selected_subgraph:
                vertex = _selected_vertex(egi, context.selected_subgraph)
                return TransformationResult(
                    True,
                    _without_isolated_vertex(egi, vertex),
                    None,
                    {"rule": "CONSTANT_EXISTENCE", "erased_vertex": str(vertex.id)},
                )
            name = context.insertion_egif.strip()
            new_id = _fresh_id(egi, "constant_vertex")
            area = dict(egi.area)
            area[context.target_area] = area.get(
                context.target_area, frozenset()
            ) | frozenset([new_id])
            result = _rebuild_graph(
                egi,
                V=egi.V | {Vertex(new_id, label=name, is_generic=False)},
                area=frozendict(area),
            )
            return TransformationResult(
                True,
                result,
                None,
                {
                    "rule": "CONSTANT_EXISTENCE",
                    "inserted_vertex": str(new_id),
                    "target_area": str(context.target_area),
                },
            )
        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class ConstantIdentityRule(FormalTransformationRule):
    """Dau Def 24.10, Constant Identity Rule (p.269), with the text the
    author ruled on 2026-11-25 (the print carries "(ve, vf)" and "into d"
    over from the rule above it): "Let C ∈ C be a constant name. Let v, w be
    vertices with ρ(v) = ρ(w) = C. Let c be a context with c ≤ ctx(v) and
    c ≤ ctx(w). Then arbitrary identity-links id with ν(id) = (v, w) may be
    inserted into c or erased from c." An equivalence in any context.

    Two selected vertices and ``target_area`` (c) is the insertion; one
    selected identity link is the erasure. The link is scribed from the
    vertex whose id sorts first — the rule is symmetric in v and w, and the
    choice must be the graph's, not a set's iteration order."""

    def get_rule_name(self) -> str:
        return "CONSTANT_IDENTITY (Constant Identity)"

    def _link(self, context: TransformationContext) -> Optional[ElementID]:
        egi = context.source_egi
        if len(context.selected_subgraph) != 1:
            return None
        (only,) = context.selected_subgraph
        return only if only in egi.nu else None

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        egi = context.source_egi
        by_id = {v.id: v for v in egi.V}
        link = self._link(context)
        if link is not None:
            ends = egi.nu[link]
            if egi.rel.get(link) != "=" or len(set(ends)) != 2:
                return False, f"{link} is not an identity link between two vertices"
            area = egi.get_context(link)
        elif len(context.selected_subgraph) == 2 and all(
            x in by_id for x in context.selected_subgraph
        ):
            ends = tuple(sorted(context.selected_subgraph))
            area = context.target_area
            if area != egi.sheet and area not in {c.id for c in egi.Cut}:
                return False, f"Target area {area} does not exist"
        else:
            return False, (
                "The constant identity rule names two vertices and a context, "
                "or one identity link"
            )
        names = {by_id[x].label if _is_constant(by_id[x]) else None for x in ends}
        if None in names or len(names) != 1:
            return False, (
                "Both vertices must carry the same constant name "
                "(Def 24.10, p.269: ρ(v) = ρ(w) = C)"
            )
        if link is None:
            for x in ends:
                if not self._encloses(egi, egi.get_context(x), area):
                    return False, (
                        f"Target area {area} is not enclosed by the context of "
                        f"{x} (Def 24.10, p.269: c ≤ ctx(v) and c ≤ ctx(w))"
                    )
        refusal = _refuse_quotation_boundary(egi, area, context.selected_subgraph)
        if refusal:
            return False, refusal
        return True, None

    @staticmethod
    def _encloses(
        egi: RelationalGraphWithCuts, outer: ElementID, inner: ElementID
    ) -> bool:
        """``inner ≤ outer``: ``outer`` is ``inner`` or an area enclosing it."""
        current = inner
        while True:
            if current == outer:
                return True
            if current == egi.sheet:
                return False
            current = egi.get_context(current)

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        ok, error_msg = self.check_preconditions(context)
        if not ok:
            return TransformationResult(False, None, error_msg, {})
        try:
            egi = context.source_egi
            link = self._link(context)
            if link is not None:
                result = _rebuild_graph(
                    egi,
                    E=frozenset(e for e in egi.E if e.id != link),
                    nu=frozendict({k: v for k, v in egi.nu.items() if k != link}),
                    rel=frozendict({k: v for k, v in egi.rel.items() if k != link}),
                    area=frozendict(
                        {k: frozenset(x for x in contents if x != link)
                         for k, contents in egi.area.items()}
                    ),
                )
                return TransformationResult(
                    True, result, None,
                    {"rule": "CONSTANT_IDENTITY", "erased_link": str(link)},
                )
            # ν(id) = (v, w) in the order the two are named, where they are
            # named in order (``edge_vertices``); else by id. Either way is
            # the rule's — its hypothesis is symmetric in v and w (Def 24.10,
            # p.269) — so the way is the caller's to say: a merge erases the
            # vertex at its edge's second end (Def 16.6, p.174; R27).
            named = tuple(context.edge_vertices)
            if len(named) == 2 and set(named) == set(context.selected_subgraph):
                v, w = named
            else:
                v, w = sorted(context.selected_subgraph)
            new_id = _fresh_id(egi, "constant_identity")
            area = dict(egi.area)
            area[context.target_area] = area.get(
                context.target_area, frozenset()
            ) | frozenset([new_id])
            result = _rebuild_graph(
                egi,
                E=egi.E | {Edge(new_id)},
                nu=frozendict({**egi.nu, new_id: (v, w)}),
                rel=frozendict({**egi.rel, new_id: "="}),
                area=frozendict(area),
            )
            return TransformationResult(
                True, result, None,
                {
                    "rule": "CONSTANT_IDENTITY",
                    "inserted_link": str(new_id),
                    "target_area": str(context.target_area),
                },
            )
        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class EdgeInsertionRule(FormalTransformationRule):
    """Dau Def 15.2, inserting an edge (p.163). Erasing an edge e from ctx(e)
    leaves every vertex standing (V^(e) := V), and "G is derived from G^(e) by
    inserting the edge e into the context c"; the rule allows it when c is
    negative. So an edge may be inserted onto vertices already in the graph:
    ``*x ~[ ]`` becomes ``*x ~[ (P x)]``. One-way, as INS is.

    ``target_area`` is the context c, ``edge_vertices`` the vertices in
    argument order (a vertex may recur), and ``insertion_egif`` the bare
    relation name; ``=`` is the identity relation. The result must be an EGI,
    so each vertex's context must enclose the target (Def 12.5, p.123) and
    the name must keep the arity it already has (Def 12.6-12.7, p.124).

    Until 2026-11-27 nothing performed this move: INS takes content that
    stands alone, and standalone content cannot name a line of the host (the
    calculus suite's ``ins-edge-has-no-entry-point``). An edge together with
    a vertex of its own is not this rule — insert the vertex first."""

    def get_rule_name(self) -> str:
        return "INS_EDGE (Edge Insertion)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        egi = context.source_egi
        target = context.target_area
        if target not in egi.area:
            return False, f"Target area {target} does not exist"
        if context.area_polarity != AreaPolarity.NEGATIVE:
            return False, (
                "An edge is inserted only into a negative context "
                "(Dau Def 15.2, p.163: odd nesting depth)"
            )
        hooks = tuple(context.edge_vertices)
        if not hooks:
            return False, (
                "INS_EDGE hooks an edge onto vertices already in the graph and "
                "none was named. Content that stands alone is inserted by INS."
            )
        vertices = {v.id for v in egi.V}
        for hook in hooks:
            if hook not in vertices:
                return False, f"{hook} is not a vertex of this graph"
        relation = context.insertion_egif or ""
        if not relation or any(ch.isspace() or ch in '()[]~"*' for ch in relation):
            return False, (
                "INS_EDGE needs the relation name of the edge and nothing else "
                f"(got {relation!r}); the vertices are named by their ids"
            )
        refusal = _refuse_quotation_boundary(egi, target, frozenset(hooks))
        if refusal:
            return False, refusal
        reach = [target]
        while reach[-1] != egi.sheet:
            reach.append(egi.get_context(reach[-1]))
        for hook in hooks:
            if egi.get_context(hook) not in reach:
                return False, (
                    f"Vertex {hook} stands in {egi.get_context(hook)}, which does "
                    f"not enclose {target}: an edge's context must lie within "
                    f"each of its vertices' contexts (Dau Def 12.5, p.123)"
                )
        arity = {"=": 2}
        for edge_id, ends in egi.nu.items():
            arity.setdefault(egi.rel[edge_id], len(ends))
        if arity.get(relation, len(hooks)) != len(hooks):
            return False, (
                f"{relation} has arity {arity[relation]} and {len(hooks)} "
                f"vertices were named: a relation name has one arity "
                f"(Dau Def 12.6-12.7, p.124)"
            )
        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        precondition_ok, error_msg = self.check_preconditions(context)
        if not precondition_ok:
            return TransformationResult(False, None, error_msg, {})
        try:
            egi = context.source_egi
            hooks = tuple(context.edge_vertices)
            new_id = _fresh_id(egi, "inserted_edge")
            area = dict(egi.area)
            area[context.target_area] = area.get(
                context.target_area, frozenset()
            ) | frozenset([new_id])
            result = _rebuild_graph(
                egi,
                E=egi.E | {Edge(new_id)},
                nu=frozendict({**egi.nu, new_id: hooks}),
                rel=frozendict({**egi.rel, new_id: context.insertion_egif}),
                area=frozendict(area),
            )
            return TransformationResult(
                True, result, None,
                {
                    "rule": "INS_EDGE",
                    "inserted_edge": str(new_id),
                    "target_area": str(context.target_area),
                },
            )
        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class VertexIterationRule(FormalTransformationRule):
    """Dau Def 15.2, iteration, second clause (p.162): "If v ∈ V is a vertex,
    and if c ≤ ctx(v) is a cut, then a new vertex w and an identity edge
    between v and w may be inserted into c." An equivalence in any context;
    the author ruled it a rule in its own right on 2026-11-25 (R2, option A).

    One selected vertex and ``target_area`` (the cut c). The new vertex is
    generic, and the identity edge runs from v to it. This is the only rule
    that carries a line standing above a cut into that cut, and so the first
    step of ``derived_rules.iterate_and_join`` into a deeper area. Its inverse
    is a merge of w into v (Def 16.6, p.174)."""

    def get_rule_name(self) -> str:
        return "ITERATE_VERTEX (Iteration, second clause)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        egi = context.source_egi
        vertex = _selected_vertex(egi, context.selected_subgraph)
        if vertex is None:
            return False, "The second iteration clause names exactly one vertex"
        if context.target_area not in {c.id for c in egi.Cut}:
            return False, (
                f"Target area {context.target_area} is not a cut "
                f"(Dau Def 15.2, p.162: c is a cut)"
            )
        if not ConstantIdentityRule._encloses(
            egi, egi.get_context(vertex.id), context.target_area
        ):
            return False, (
                f"Target area {context.target_area} is not enclosed by the "
                f"context of {vertex.id} (Dau Def 15.2, p.162: c ≤ ctx(v))"
            )
        refusal = _refuse_quotation_boundary(
            egi, context.target_area, context.selected_subgraph,
            allow_whole_unit=False, deep=True,
        )
        if refusal:
            return False, refusal
        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        ok, error_msg = self.check_preconditions(context)
        if not ok:
            return TransformationResult(False, None, error_msg, {})
        try:
            egi = context.source_egi
            (v,) = context.selected_subgraph
            w = _fresh_id(egi, "iterated_vertex")
            link = _fresh_id(egi, "iterated_identity")
            area = dict(egi.area)
            area[context.target_area] = area.get(
                context.target_area, frozenset()
            ) | frozenset([w, link])
            result = _rebuild_graph(
                egi,
                V=egi.V | {Vertex(w)},
                E=egi.E | {Edge(link)},
                nu=frozendict({**egi.nu, link: (v, w)}),
                rel=frozendict({**egi.rel, link: "="}),
                area=frozendict(area),
            )
            return TransformationResult(
                True, result, None,
                {
                    "rule": "ITERATE_VERTEX",
                    "new_vertex": str(w),
                    "identity_edge": str(link),
                    "target_area": str(context.target_area),
                },
            )
        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class IdentityOrientationRule(FormalTransformationRule):
    """Dau Def 12.14 (p.137), changing the orientation of an identity-edge:
    "Let e ∈ E^id be an identity-edge with ν(e) = (v1, v2) … ν′(e) = (v2, v1)."
    One of the three transformation rules for ligatures; an equivalence in any
    context, with no condition but that e be an identity edge.

    One selected edge; no target. New 2026-11-29 (the author's ruling R20): the
    identity edge an iteration adds runs from the copy to the vertex already
    there (Def 15.2, p.164), and the edge a split scribes runs from the old
    vertex to the new (Def 16.6, p.173), so ``derived_rules.deiterate_joined``
    turns the split's edge before it deiterates. Reached by ``apply_rule``
    only: the protocol and both web routes do not offer it. Nothing of the
    quotation apparatus is turned."""

    def get_rule_name(self) -> str:
        return "ORIENT_IDENTITY (Changing the orientation of an identity-edge)"

    def check_preconditions(
        self, context: TransformationContext
    ) -> Tuple[bool, Optional[str]]:
        egi = context.source_egi
        if len(context.selected_subgraph) != 1:
            return False, "Changing an orientation names exactly one identity edge"
        (edge,) = context.selected_subgraph
        if edge not in egi.nu or egi.rel.get(edge) != "=" or len(egi.nu[edge]) != 2:
            return False, (
                f"{edge} is not an identity edge "
                f"(Dau Def 12.14, p.137: e ∈ E^id with ν(e) = (v1, v2))"
            )
        refusal = _refuse_quotation_boundary(
            egi, egi.get_context(edge), context.selected_subgraph,
            allow_whole_unit=False, deep=True,
        )
        if refusal:
            return False, refusal
        return True, None

    def apply_transformation(
        self, context: TransformationContext
    ) -> TransformationResult:
        ok, error_msg = self.check_preconditions(context)
        if not ok:
            return TransformationResult(False, None, error_msg, {})
        try:
            egi = context.source_egi
            (edge,) = context.selected_subgraph
            v1, v2 = egi.nu[edge]
            result = _rebuild_graph(egi, nu=frozendict({**egi.nu, edge: (v2, v1)}))
            return TransformationResult(
                True, result, None,
                {"rule": "ORIENT_IDENTITY", "identity_edge": str(edge)},
            )
        except Exception as e:
            return TransformationResult(False, None, str(e), {})


class FormalTransformationEngine:
    """Engine for applying formal EG transformation rules."""

    def __init__(self):
        self.rules = {
            "DC+": DoubleCutInsertionRule(),
            "DC-": DoubleCutErasureRule(),
            "INS": InsertionRule(),
            "ERA": ErasureRule(),
            "IT+": IterationRule(),
            "IT-": DeiterationRule(),
            "HEAVY_DOT": HeavyDotInsertionRule(),
            "VERTEX_ERA": VertexErasureRule(),
            "CONSTANT_EXISTENCE": ConstantExistenceRule(),
            "CONSTANT_IDENTITY": ConstantIdentityRule(),
            "ITERATE_VERTEX": VertexIterationRule(),
            "INS_EDGE": EdgeInsertionRule(),
            "ORIENT_IDENTITY": IdentityOrientationRule(),
        }

    def apply_rule(
        self,
        rule_name: str,
        source_egi: RelationalGraphWithCuts,
        target_area: ElementID,
        selected_subgraph: FrozenSet[ElementID],
        insertion_egif: Optional[str] = None,
        links: Tuple[Tuple[ElementID, ElementID], ...] = (),
        edge_vertices: Tuple[ElementID, ...] = (),
    ) -> TransformationResult:
        """Apply a transformation rule to an EGI.

        ``edge_vertices`` is INS_EDGE's — the vertices the new edge hooks,
        in argument order, with the relation's bare name in ``insertion_egif``
        (see ``EdgeInsertionRule``) — and, since 2026-11-30, CONSTANT_IDENTITY's:
        its two vertices in the order the link is to run (see
        ``ConstantIdentityRule``; without it the link runs by id, as before).

        ``links`` is IT+'s alone: pairs (v, w) joining the copy of v to a
        vertex w already in the target area (see ``IterationRule``).

        ``insertion_egif`` is INS's content — what to insert. INS adds *new*
        ink, so it cannot be named by ``selected_subgraph``, which holds ids of
        elements already in ``source_egi``. Without it INS now refuses rather
        than reporting success on an unchanged graph. For CONSTANT_EXISTENCE
        it carries the bare name of the constant to insert.

        VERTEX_ERA, and the erasing direction of the two constant rules, take
        no target: the element named has its own context.
        """

        if rule_name not in self.rules:
            return TransformationResult(
                success=False,
                result_egi=None,
                error_message=f"Unknown rule: {rule_name}",
                changes_made={},
            )

        rule = self.rules[rule_name]

        # Calculate area polarity
        polarity, nesting_depth = rule.calculate_area_polarity(source_egi, target_area)

        # Create transformation context
        context = TransformationContext(
            source_egi=source_egi,
            target_area=target_area,
            selected_subgraph=selected_subgraph,
            area_polarity=polarity,
            nesting_depth=nesting_depth,
            insertion_egif=insertion_egif,
            links=tuple(links or ()),
            edge_vertices=tuple(edge_vertices or ()),
        )

        # Apply the rule
        return rule.apply_transformation(context)

    def get_available_rules(self) -> List[str]:
        """Get list of available transformation rules."""
        return list(self.rules.keys())

    def describe_rule(self, rule_name: str) -> str:
        """Get description of a transformation rule."""
        if rule_name not in self.rules:
            return f"Unknown rule: {rule_name}"

        return self.rules[rule_name].get_rule_name()


def create_test_egi() -> RelationalGraphWithCuts:
    """Create a test EGI for demonstration purposes."""

    # Create a simple EGI with vertices A and B
    vertex_a = Vertex(ElementID("A"))
    vertex_b = Vertex(ElementID("B"))

    return RelationalGraphWithCuts(
        V=frozenset([vertex_a, vertex_b]),
        E=frozenset(),
        nu=frozendict(),
        sheet=ElementID("sheet"),
        Cut=frozenset(),
        area=frozendict(
            {ElementID("sheet"): frozenset([ElementID("A"), ElementID("B")])}
        ),
        rel=frozendict(),
    )


def demonstrate_transformation_rules():
    """Demonstrate each transformation rule with test sequences."""

    print("🔧 Formal EG Transformation Rules Demonstration")
    print("=" * 50)

    engine = FormalTransformationEngine()
    test_egi = create_test_egi()

    print(
        f"Starting EGI: {len(test_egi.V)} vertices, {len(test_egi.E)} edges, {len(test_egi.Cut)} cuts"
    )
    print(f"Sheet contents: {list(test_egi.area[ElementID('sheet')])}")
    print()

    # Test each rule
    test_cases = [
        {
            "rule": "DC+",
            "description": "Insert double cut around vertex A",
            "target_area": ElementID("sheet"),
            "selected_subgraph": frozenset([ElementID("A")]),
        },
        {
            "rule": "INS",
            "description": "Insert new vertex in negative area",
            "target_area": ElementID("sheet"),  # Will be updated after DC+
            "selected_subgraph": frozenset([ElementID("new_vertex_C")]),
        },
        {
            "rule": "IT+",
            "description": "Iterate vertex B",
            "target_area": ElementID("sheet"),
            "selected_subgraph": frozenset([ElementID("B")]),
        },
    ]

    current_egi = test_egi

    for i, test_case in enumerate(test_cases):
        print(f"🎯 Test {i+1}: {test_case['rule']} - {test_case['description']}")

        # Special handling for INS - needs negative area
        if test_case["rule"] == "INS" and i > 0:
            # Look for a cut area from previous transformations
            cut_areas = [
                area_id
                for area_id in current_egi.area.keys()
                if str(area_id).startswith("dc_inner")
            ]
            if cut_areas:
                test_case["target_area"] = cut_areas[0]

        result = engine.apply_rule(
            test_case["rule"],
            current_egi,
            test_case["target_area"],
            test_case["selected_subgraph"],
        )

        if result.success:
            print(f"   ✅ SUCCESS")
            print(f"   Changes: {result.changes_made}")
            current_egi = result.result_egi
            print(
                f"   Result: {len(current_egi.V)}V, {len(current_egi.E)}E, {len(current_egi.Cut)}C"
            )
        else:
            print(f"   ❌ FAILED: {result.error_message}")

        print()

    print(
        f"📊 Final EGI: {len(current_egi.V)} vertices, {len(current_egi.E)} edges, {len(current_egi.Cut)} cuts"
    )

    return engine, current_egi


if __name__ == "__main__":
    demonstrate_transformation_rules()
