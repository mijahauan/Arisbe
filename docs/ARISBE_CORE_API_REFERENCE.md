# Arisbe Core API Reference

**Last Generated**: 2026-11-29T22:47:52-06:00  
**Source of truth**: `tools/core_protection_system.py` (`protected_modules`)  
**Module count**: 15

---

## Overview

This document provides API documentation for Arisbe's protected core modules. These modules form the mathematical foundation validated by the core test suite. Modifying any module listed below requires explicit authorization (`touch .core_modification_authorized`).

To regenerate this file, run `python tools/extract_core_api.py`.

---

::: {.content-hidden when-format="html"}
*The full symbol reference is included in the web/HTML edition only. The print and epub editions omit it for length — browse and search it in the HTML book, or read `docs/ARISBE_CORE_API_REFERENCE.md` in the repository.*
:::

::: {.content-visible when-format="html"}

## correspondence_attestation.py

**Path**: `src/correspondence_attestation.py`  
**Status**: Protected Core Module

### Module Description

Runtime attestation of the linear-graphical correspondence invariant.

docs/LINEAR_GRAPHICAL_CORRESPONDENCE.md §6 ("Boundary events — when the
invariant attaches") names the points at which correspondence becomes
mandatory: save to tomos corpus, assert in Agon, apply a transformation
rule, load from corpus, and (future) submit a stylus drawing.  §8's
first open question is whether to run the check in production as well
as in CI — "Cost: constant-factor overhead at save/load/apply time.
Benefit: catches drift in production, not only in CI."

This module is the answer to that question.  It exposes:

- ``check_correspondence(egi, dto)`` — runs every §3.3 property check
  and returns a list of human-readable failure messages.  Empty list
  means the (EGI, drawing) pair denotes the same object.
- ``attest_correspondence(egi, dto, *, context=None)`` — wraps
  ``check_correspondence``: returns None on success, raises
  ``CorrespondenceViolation`` on failure.  This is the hook for
  boundary events.
- ``is_in_correspondence(egi, dto)`` — boolean wrapper for callers
  that need a predicate, not an exception.

All three are pure functions of (EGI, LayoutDTO) and do not mutate
either argument.  They reuse the area-topology helpers from
``presentation_ops`` so the runtime check and the §7 property tests
share their internal vocabulary.

### Classes

#### `CorrespondenceViolation`

Raised when an (EGI, LayoutDTO) pair fails §3.3 correspondence.

Inherits ``AssertionError`` so it surfaces as a contract violation,
not a generic runtime error.  The exception's ``args[0]`` is the
fully formatted multi-line failure report; ``failures`` and
``context`` are exposed as attributes for callers that want
structured access.

**Methods**:

- `__init__(self, failures: Sequence[str], context: Optional[str] = None)`
  Initialize self.  See help(type(self)) for accurate signature.

#### `OverviewViolation`

Raised when an overview (EGI, LayoutDTO, collapsed-cut claims) triple is
not faithful.  Like ``CorrespondenceViolation`` it inherits ``AssertionError``
and carries the formatted failures; ``failures`` / ``context`` are exposed.

**Methods**:

- `__init__(self, failures: Sequence[str], context: Optional[str] = None)`
  Initialize self.  See help(type(self)) for accurate signature.

### Functions

#### `attest_correspondence(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO, *, context: Optional[str] = None) -> None`

Raise CorrespondenceViolation if (egi, dto) is not in correspondence.

Returns None on success.  ``context`` is a human-readable label
included in the violation message ("after applying ERA", "loading
from corpus", etc.) — pass something descriptive at every hook
point so post-mortem reports tell you which boundary event failed.

#### `attest_overview(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO, collapsed_cuts, *, context: Optional[str] = None) -> None`

Raise ``OverviewViolation`` if the overview is not faithful; else None.

The navigation-projection backstop, hooked at the overview render boundary
the way ``attest_correspondence`` is hooked at the full-drawing boundary.
``context`` is a human-readable label included in the violation message.

#### `check_correspondence(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO) -> List[str]`

Run every §3.3 property check on (egi, dto).  Returns failures.

The returned list is empty when the pair is in correspondence.
Non-empty means the pair violates one or more §3.3 properties; each
entry is a human-readable explanation of which property failed.

Properties checked, in order:
  - Totality and injectivity (every EGI element appears in the DTO
    and vice versa);
  - Containment fidelity (cut bounds geometrically contain the
    elements the EGI says are in their areas, and sub-cut bounds
    nest correctly);
  - Incidence fidelity (LigaturePath count + vertex multiset per
    predicate matches ν);
  - Identity fidelity:
      - endpoint placement (path[-1] coincides with the vertex
        position; both endpoints lie in their respective areas'
        cut bounds);
      - crossing-multiset equality (the ligature crosses each
        authorized cut's boundary exactly once and no other cut's
        boundary at all, where the authorized set is the area-tree
        path between predicate-area and vertex-area — the
        projection-independent ``crossing_sequence``);
      - shared-identity connectedness (the union of paths ending at
        a vertex forms one connected component rooted at the
        vertex's drawn position);
  - Argument order (LigaturePath.port_index sequenced by ascending
    port reproduces ν exactly).

#### `check_overview(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO, collapsed_cuts) -> List[str]`

Run the overview faithfulness checks.  Returns failures ([] = faithful).

``collapsed_cuts`` is a mapping ``{cut_id: badge}`` — the placeholders the
drawing claims, each with the badge it shows the reader (``cuts`` /
``vertices`` / ``predicates`` / ``polarity`` / ``boundary_degree``).  Pass an
empty mapping for a full (uncollapsed) drawing, where this reduces to
``check_correspondence``.

#### `is_in_correspondence(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO) -> bool`

Predicate wrapper around ``check_correspondence``.

---

## dau_kernel.py

**Path**: `src/dau_kernel.py`  
**Status**: Protected Core Module

### Module Description

The kernel: Dau's rules as an independent judge of single steps.

Two questions are answered here, and nothing else. ``legal(g, move)`` — may this
rule be applied to this graph at this place, by Dau's stated precondition? And
``licensed(g, move, h)`` — is ``h`` a result Dau's rule licenses? Every rule
the kernel judges has its licensed results built here (``LICENSED``) and a
step's result is compared with them; none is accepted on counts (2026-11-29).
Every citation is to *Mathematical Logic with Diagrams* by definition and page,
in Dau's version of 23 January 2008
(``docs/references/Dau_Mathematical_Logic_with_Diagrams.pdf``; the author's
ruling of 2026-11-29). Until that day the kernel was written to the version of
13 September 2006, whose pages run about two later; the quotations below are
the 2008 wording. Chapter 24 of that version says "object" where 2006 said
"constant" — "the object identity rule", "the existence of objects rule" —
and the names here keep "constant".

**This module imports no engine code**, and ``tests/test_dau_kernel.py`` fails
if it ever does. Its only imports from this repository are the data model
(``egi_core_dau``), the isomorphism engine (``graph_isomorphism_engine``, for
``same_graph``) and ``egif_parser_dau`` (for the content of an insertion). The
rule engine, the interaction protocol, the closure analyser and the ligature
engine are judged by this module and so may not be consulted by it.

``same_graph`` is taken from the isomorphism engine directly (the author's
ruling, 2026-11-25) rather than through ``eg_navigation``, whose import brings
the presentation algebra, the layout's data types and a road to the closure
analyser with it. What the kernel trusts is then five modules of this
repository: the three named, ``hierarchical_index`` (every graph builds one)
and ``canonical_signature`` (the isomorphism engine's colouring).

Moved here unchanged on 2026-11-25 (calculus-conformance specification §3.1)
from the calculus property suite, where it was written as the suite's oracle:
``legal`` and its helpers from ``tests/calculus_rules.py``, the licensed results
from ``tests/calculus_expected.py`` (with a ``postconditions`` check for six
rules, which the built results of 2026-11-29 replaced). The suite now
imports them from here. Which engine entry point performs each rule, and which
candidate moves the suite tries, stayed in ``tests/calculus_rules.py``: the
kernel names Dau's rules, never the code that performs them.

### Classes

#### `Move`

Move(rule: 'str', selection: 'Tuple[str, ...]' = (), target: 'Optional[str]' = None, content: 'Optional[str]' = None, hooks: 'Tuple[Tuple[str, int], ...]' = (), links: 'Tuple[Tuple[str, str], ...]' = ())

**Methods**:

- `__init__(self, rule: 'str', selection: 'Tuple[str, ...]' = (), target: 'Optional[str]' = None, content: 'Optional[str]' = None, hooks: 'Tuple[Tuple[str, int], ...]' = (), links: 'Tuple[Tuple[str, str], ...]' = ()) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `Rule`

Rule(name: 'str', cite: 'str', direction: 'str', judged: 'bool')

**Methods**:

- `__init__(self, name: 'str', cite: 'str', direction: 'str', judged: 'bool') -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `StepCheck`

StepCheck(status: 'str', why: 'str')

**Methods**:

- `__init__(self, status: 'str', why: 'str') -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

### Functions

#### `acceptable(g: 'G', m: 'Move', h: 'Optional[G]' = None) -> 'Optional[List[G]]'`

Every licensed result of a legal move (see ``licensed``).

#### `add_edge(g: 'G', relation: 'str', hooks, target: 'str') -> 'G'`

A fresh edge named ``relation`` in ``target``, on vertices already in
``g``, in the order given: ν(e) = hooks (Def 15.2, p.163).

#### `add_identity_link(g: 'G', v: 'str', w: 'str', target: 'str') -> 'G'`

A fresh identity link with ν(id) = (v, w) in ``target``.

#### `add_vertex(g: 'G', target: 'str', constant: 'Optional[str]' = None) -> 'G'`

A fresh isolated vertex in ``target``: generic, or named ``constant``.

#### `all_areas(g: 'G') -> 'List[str]'`

#### `ancestors(g: 'G', area: 'str') -> 'List[str]'`

``area`` and every context enclosing it, innermost first, ending at the sheet.

#### `check_step(g: 'G', m: 'Move', h: 'G') -> 'StepCheck'`

Is ``h`` what Dau's rule ``m`` makes of ``g``?

ACCEPTED iff ``legal(g, m)`` holds and ``h`` is ``same_graph`` to a result
the rule licenses, built here from ``g``. REJECTED when the move is not
legal or the result is not a licensed one. UNJUDGED when the kernel cannot
say: ``legal`` abstains, or nothing builds a result for the rule. An
unjudged step is not a certified one.

For two rules the licensed results are an unbounded family — an extension
may add any connected network, a rearrangement any connected ligature — so
which member is meant is read from ``h``, held to the lemma's conditions,
and that member built from ``g`` (``SHOWN_BY_THE_RESULT``).

#### `completed(g: 'G', S) -> 'set'`

S with every vertex in ctx(S) that an edge of expand(S) reaches — the
Def 12.10 (p.132) subgraph S generates (V_e ⊆ V′).

#### `dominating_nodes(g: 'G') -> 'bool'`

Dau Def 12.5: ctx(e) <= ctx(v) — each vertex's context is the edge's or encloses it.

A copy, not a move: ``tests/tarski.py`` keeps its own, because the semantic
evaluator that checks the kernel's results must not borrow from the kernel.

#### `double_cut(g: 'G', S, target: 'str') -> 'G'`

#### `edges_on(g: 'G', vid: 'str') -> 'List[str]'`

#### `elements(g: 'G') -> 'List[str]'`

#### `erase_double_cut(g: 'G', c1: 'str') -> 'G'`

#### `expand(g: 'G', ids) -> 'set'`

``ids`` with the whole contents of every cut among them.

#### `expected(g: 'G', m: 'Move') -> 'Optional[G]'`

The first licensed result, or None where none is built without the
step's own result.

#### `extend_ligature(g: 'G', v: 'str', fresh: 'int', links) -> 'G'`

Lemma 16.2 (p.170): ``fresh`` new generic vertices and one new identity
edge per pair in ``links``, all placed in ctx(v). A pair names its ends by
number: 0 is v, 1…``fresh`` the new vertices.

#### `insert(g: 'G', target: 'str', text: 'str') -> 'G'`

#### `iterate(g: 'G', S, target: 'str', links=()) -> 'G'`

Copy expand(S) into target; an edge of the copy whose vertex is outside
it keeps that vertex. Each link (v, w) adds an identity edge from the copy
of v to w, in target: ν′(e_v,w) = ((v, 2), (w, 1)) (Def 15.2, p.164).

#### `iterate_vertex(g: 'G', v: 'str', target: 'str', outward: 'bool' = True) -> 'G'`

A fresh generic vertex in ``target`` and an identity edge joining it to
``v``, also in ``target`` (Def 15.2, second iteration clause, p.162).

#### `legal(g: 'G', m: 'Move') -> 'Verdict'`

#### `licensed(g: 'G', m: 'Move', h: 'Optional[G]' = None) -> 'Tuple[Optional[List[G]], str]'`

The licensed results of a legal move, and — where there is none — why.
None for a rule nothing builds, and for the two rules of
``SHOWN_BY_THE_RESULT`` when no result is given.

#### `maps_carried(g: 'G', h: 'G') -> 'List[str]'`

The B-min maps must survive the step for every element that survives.

There is no alphabet clause, and that is a decision, not an omission. This
held ``set(g.alphabet.R) <= set(h.alphabet.R)`` — the alphabet must never
lose a relation name — until the alphabet stopped being stored
(egi_core_dau, 2026-09-24: derived from the ink, never kept). Derived,
``h.alphabet.R`` *is* ``set(h.rel.values())``, so the clause says only
"every name g uses, h uses too", which ERA falsifies by design the moment
it erases a name's last edge — 1,205 of them in the default mode alone.
The nearest true replacement, "h's alphabet equals h's own relation names",
is true by construction of ``derive_alphabet`` and would test that function
rather than the calculus; it is tested where it belongs, in
``test_alphabet_derivation.py``. So the clause is gone rather than
weakened.

``rho`` stays, and means something it did not before: derived, ρ(v) is the
label of the vertex object itself, so "a surviving vertex keeps its
constant" is now a claim about the step's ink and not about a summary
travelling alongside it.

#### `merge_into(g: 'G', v1: 'str', v2: 'str', e: 'str') -> 'G'`

Def 16.6 (p.174): v2 and the identity edge e are erased, and v1 stands
on every hook v2 stood on.

#### `move_branch(g: 'G', e: 'str', i: 'int', vb: 'str') -> 'G'`

Lemma 16.1 (p.167): v_a replaced by v_b on the hook (e, i).

#### `positive(g: 'G', area: 'str') -> 'bool'`

The sheet is positive; an outermost cut's area is negative (the reading
the calculus requires — Def 12.4's printed count includes the cut itself).

#### `rearrange_ligature(g: 'G', W, new, links, hooks) -> 'G'`

Def 16.4 (p.172): (W, F) replaced by a new ligature (W′, F′) in the
same context. ``new`` gives W′, one entry per vertex — None for a generic
vertex, else its constant; ``links`` gives F′ as pairs of positions in
``new``; ``hooks`` says, for each hook (e, i) that stood on a vertex of W,
the position of the vertex of W′ it now stands on.

#### `remove(g: 'G', X) -> 'G'`

#### `retract_ligature(g: 'G', W, w0: 'str') -> 'G'`

Lemma 16.3 (p.171): W without w0, and F, are removed, and every hook that
stood on a vertex of W stands on w0.

#### `same_graph(g: 'G', h: 'G') -> 'bool'`

Whether two EGIs are one graph up to the names of their elements — full
isomorphism over every vertex, edge and cut. Settled by the names the two
share where that can be done (``_same_keeping_names``), and otherwise by
the search (``_isomorphic_by_search``).

#### `split_vertex(g: 'G', v: 'str', hooks, target: 'str', named: 'bool' = False) -> 'G'`

Def 16.6 (p.173): a new vertex v′ and a new identity edge with
ν(e′) = (v, v′), both in ``target``; on each hook named, v′ replaces v.
v′ is generic — or, with ``named``, carries v's own constant (the author's
ruling of 2026-11-28; §24.4, p.273).

#### `theta(g: 'G', v: 'str', w: 'str', without: 'Optional[str]' = None) -> 'bool'`

Def 15.1 (Θ, p.161), stated here from the book, not from the engine.

"vΘw iff there exist vertices v1, ..., vn (n ∈ N) with 1. either v = v1
and vn = w, or w = v1 and vn = v, 2. ctx(v1) ≥ ctx(v2) ≥ ... ≥ ctx(vn),
and 3. for each i = 1, ..., n − 1, there exists an identity edge
ei = {vi, vi+1} between vi and vi+1 with ctx(ei) = ctx(vi+1)."

Clause 3 is what distinguishes Θ from bare `=`-connectivity: an identity
edge may lawfully lie DEEPER than the vertices it joins (Def 12.5, p.123,
asks only that each vertex's context enclose the edge's), but there it
asserts an identity under a cut rather than wiring two spots into one
ligature, and Θ does not hold. Clause 2 makes each chain run inward, so
the two orientations of clause 1 are separate claims — Dau notes Θ is
reflexive and symmetric but not transitive (p.161).

``without`` sets one identity edge aside, which is how Lemma 16.1's side
condition is asked: does the join survive the hook about to be moved?

#### `tops(g: 'G', X: 'set') -> 'List[str]'`

#### `turn_identity_edge(g: 'G', e: 'str') -> 'G'`

Def 12.14 (p.137): ν′(e) = (v2, v1), and nothing else changes.

---

## egi_core_dau.py

**Path**: `src/egi_core_dau.py`  
**Status**: Protected Core Module

### Module Description

Dau-compliant Existential Graph Instance (EGI) core implementation.
Follows Frithjof Dau's exact 6+1 component definition from "Mathematical Logic with Diagrams".

This implementation replaces the previous "Context" model with Dau's formal:
- 6-component Relational Graph with Cuts: (V, E, ν, ⊤, Cut, area)
- 7th component: rel mapping for relation names
- Proper area/context distinction for diagram generation
- Support for isolated vertices ("heavy dots")

### Classes

#### `Alphabet`

Manages variable naming for EGIF generation.

**Methods**:

- `__init__(self)`
  Initialize self.  See help(type(self)) for accurate signature.
- `get_fresh_name(self) -> str`
  Get fresh variable name.
- `reserve_name(self, name: str)`
  Reserve a variable name.

#### `AlphabetDAU`

Dau's Alphabet (C, F, R, ar). Use with RelationalGraphWithCuts to enable
arity and membership validations. Set ar(c)=1 implicitly for c∈C unless provided.

**Methods**:

- `__init__(self, C: FrozenSet[str] = frozenset(), F: FrozenSet[str] = frozenset(), R: FrozenSet[str] = frozenset(), ar: frozendict.frozendict[str, int] = frozendict.frozendict({})) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).
- `with_defaults(self) -> 'AlphabetDAU'`
  Return a copy where all constants have arity 1 in ar if not already set.

#### `AreaPolarity`

Polarity of an area based on nesting depth of cuts.

Recto (positive): even nesting depth (0, 2, 4, ...) — the sheet and areas
enclosed by an even number of cuts.
Verso (negative): odd nesting depth (1, 3, 5, ...) — areas enclosed by
an odd number of cuts.

#### `Cut`

Cut in Dau's formalism - represents negation context.

**Methods**:

- `__init__(self, id: str) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `Edge`

Edge in Dau's formalism - represents a relation with incident vertices.

**Methods**:

- `__init__(self, id: str) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `RelationalGraphWithCuts`

Dau's exact 6+1 component definition of Relational Graph with Cuts.

Components (Definition 12.1):
1. V - finite set of vertices
2. E - finite set of edges
3. ν - mapping from edges to vertex sequences
4. ⊤ - sheet of assertion (single element)
5. Cut - finite set of cuts
6. area - mapping defining containment
7. rel - mapping from edges to relation names (7th component)

Constraints:
- V, E, Cut are pairwise disjoint
- ⊤ ∉ V ∪ E ∪ Cut
- area satisfies all formal constraints from Definition 12.1

**Methods**:

- `__init__(self, V: FrozenSet[egi_core_dau.Vertex], E: FrozenSet[egi_core_dau.Edge], nu: frozendict.frozendict[str, typing.Tuple[str, ...]], sheet: str, Cut: FrozenSet[egi_core_dau.Cut], area: frozendict.frozendict[str, typing.FrozenSet[str]], rel: frozendict.frozendict[str, str], alphabet: Optional[ForwardRef('AlphabetDAU')] = None, rho: frozendict.frozendict[str, typing.Optional[str]] = frozendict.frozendict({}), variable_names: frozendict.frozendict[str, str] = frozendict.frozendict({}), sort: frozendict.frozendict[str, str] = frozendict.frozendict({}), quotation: frozendict.frozendict[str, str] = frozendict.frozendict({}), hierarchical_index: Optional[ForwardRef('HierarchicalIndex')] = None, _vertex_map: frozendict.frozendict[str, egi_core_dau.Vertex] = None, _edge_map: frozendict.frozendict[str, egi_core_dau.Edge] = None, _cut_map: frozendict.frozendict[str, egi_core_dau.Cut] = None) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__post_init__(self)`
  Validate Dau's formal constraints and build derived mappings.
- `__repr__(self)`
  Return repr(self).
- `add_vertex_to_ligature(self, edge_id: str, hook_position: int, new_vertex: egi_core_dau.Vertex, context_id: str) -> 'RelationalGraphWithCuts'`
  Add vertex to ligature (Definition 12.14).
- `apply_isomorphism(self, vertex_mapping: Dict[str, str], edge_mapping: Dict[str, str], cut_mapping: Dict[str, str]) -> 'RelationalGraphWithCuts'`
  Apply isomorphism transformation (Definition 12.14).
- `area_polarity(self, area_id: str) -> Tuple[ForwardRef('AreaPolarity'), int]`
  Canonical polarity and nesting depth for an area (sheet or cut).
- `change_identity_edge_orientation(self, edge_id: str) -> 'RelationalGraphWithCuts'`
  Change orientation of identity edge (Definition 12.14).
- `get_all_elements(self) -> FrozenSet[str]`
  Get all element IDs in the EGI (vertices, edges, cuts).
- `get_area(self, context_id: str) -> FrozenSet[str]`
  Get area of context - direct contents only (non-recursive).
- `get_branch_count(self, vertex_id: str) -> int`
  Get number of branches (hooks) for vertex.
- `get_context(self, element_id: str) -> str`
  Get the context that directly contains this element.
- `get_cut(self, cut_id: str) -> egi_core_dau.Cut`
  Get cut by ID.
- `get_edge(self, edge_id: str) -> egi_core_dau.Edge`
  Get edge by ID.
- `get_full_context(self, context_id: str) -> FrozenSet[str]`
  Get full context of a cut - all elements it contributes to SoA (recursive).
- `get_hooks(self, edge_id: str) -> List[Tuple[str, int]]`
  Get all hooks for an edge as (edge_id, position) pairs.
- `get_identity_edge_as_set(self, edge_id: str) -> FrozenSet[str]`
  Get identity edge as unordered set {v1, v2} per Dau's suggestion.
- `get_identity_edges(self) -> FrozenSet[str]`
  Get all identity edges (edges with relation name '=').
- `get_incident_vertices(self, edge_id: str) -> Tuple[str, ...]`
  Get incident vertices for edge via ν mapping.
- `get_isolated_vertices(self) -> FrozenSet[str]`
  Get all isolated vertices.
- `get_ligature_graph(self) -> Tuple[FrozenSet[str], FrozenSet[Tuple[str, str]]]`
  Get ligature graph (V, Eid) as vertex set and edge pairs.
- `get_ligatures(self) -> List[FrozenSet[str]]`
  Get all ligatures as connected components of identity edges.
- `get_nesting_depth(self, element_id: str) -> int`
  Get nesting depth of element (number of cuts enclosing it).
- `get_relation_name(self, edge_id: str) -> str`
  Get relation name for edge.
- `get_vertex(self, vertex_id: str) -> egi_core_dau.Vertex`
  Get vertex by ID.
- `get_vertex_at_hook(self, edge_id: str, position: int) -> str`
  Get vertex attached to hook (edge_id, position).
- `get_vertex_hooks(self, vertex_id: str) -> List[Tuple[str, int]]`
  Get all hooks that vertex is attached to.
- `get_vertex_ligature(self, vertex_id: str) -> FrozenSet[str]`
  Get the ligature containing the specified vertex.
- `has_dominating_nodes(self) -> bool`
  Check if graph has dominating nodes (Dau's Definition 12.5).
- `is_branching_point(self, vertex_id: str) -> bool`
  Check if vertex is a branching point (attached to more than 2 hooks).
- `is_evenly_enclosed(self, element_id: str) -> bool`
  Check if element is evenly enclosed (Dau's Definition 12.4).
- `is_negative_context(self, context_id: str) -> bool`
  Check if context is negative (evenly enclosed cut).
- `is_oddly_enclosed(self, element_id: str) -> bool`
  Check if element is oddly enclosed (Dau's Definition 12.4).
- `is_positive_context(self, context_id: str) -> bool`
  Check if context is positive (sheet or oddly enclosed cut).
- `is_vertex_isolated(self, vertex_id: str) -> bool`
  Check if vertex is isolated (not incident to any edge).
- `remove_vertex_from_ligature(self, vertex_id: str) -> 'RelationalGraphWithCuts'`
  Remove vertex from ligature (reverse of add_vertex_to_ligature).
- `replace_vertex_on_hook(self, edge_id: str, position: int, new_vertex_id: str) -> 'RelationalGraphWithCuts'`
  Replace vertex on hook (edge_id, position) with new vertex (Definition 12.9).
- `with_cut(self, cut: egi_core_dau.Cut, context_id: str = None) -> 'RelationalGraphWithCuts'`
  Create new graph with additional cut.
- `with_edge(self, edge: egi_core_dau.Edge, vertex_sequence: Tuple[str, ...], relation_name: str, context_id: str = None) -> 'RelationalGraphWithCuts'`
  Create new graph with additional edge.
- `with_quotation(self, name_vertex: egi_core_dau.Vertex, *, context_id: str = None, sort_name: str = 'proposition', quotation_cut: Optional[egi_core_dau.Cut] = None) -> 'RelationalGraphWithCuts'`
  Install a quotation: a NEW sorted name vertex + a NEW empty
- `with_quotation_binding(self, vertex_id: str, cut_id: str, *, sort_name: Optional[str] = None) -> 'RelationalGraphWithCuts'`
  Flag an EXISTING cut as the quotation area of an EXISTING vertex.
- `with_sort(self, vertex_id: str, sort_name: str) -> 'RelationalGraphWithCuts'`
  Create new graph with the given vertex carrying a second-order sort.
- `with_vertex(self, vertex: egi_core_dau.Vertex) -> 'RelationalGraphWithCuts'`
  Create new graph with additional vertex in sheet of assertion.
- `with_vertex_in_context(self, vertex: egi_core_dau.Vertex, context_id: str) -> 'RelationalGraphWithCuts'`
  Create new graph with additional vertex in specified context.
- `with_vertex_moved_to_context(self, vertex_id: str, new_context_id: str) -> 'RelationalGraphWithCuts'`
  Return a new graph with the given vertex relocated to a different context.
- `without_element(self, element_id: str) -> 'RelationalGraphWithCuts'`
  Create new graph without specified element.
- `without_quotation(self, cut_id: str) -> 'RelationalGraphWithCuts'`
  Remove a quotation atomically: the flagged cut + its whole subtree

#### `Vertex`

Vertex in Dau's formalism - can be generic (*x) or constant ("Socrates").

**Methods**:

- `__init__(self, id: str, label: Optional[str] = None, is_generic: bool = True) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__post_init__(self)`
- `__repr__(self)`
  Return repr(self).

### Functions

#### `create_cut() -> egi_core_dau.Cut`

Create new cut with unique ID.

#### `create_edge() -> egi_core_dau.Edge`

Create new edge with unique ID.

#### `create_empty_graph() -> egi_core_dau.RelationalGraphWithCuts`

Create empty graph (Dau's G_∅).

#### `create_vertex(label: Optional[str] = None, is_generic: bool = True) -> egi_core_dau.Vertex`

Create new vertex with unique ID.

#### `derive_alphabet(graph: 'RelationalGraphWithCuts') -> egi_core_dau.AlphabetDAU`

Read the alphabet Σ = (C, F, R, ar) a graph's own ink implies.

Dau's Def 12.6-12.7 (p.124) gives each name **one** arity, so a graph using
one name at two arities has no alphabet and this refuses rather than
inventing one. It used to take the *maximum* of the arities seen, which
produced an alphabet no graph satisfied and surfaced later, in validation,
as an "Arity mismatch" pointing at an edge rather than at the real fault.

Measured before that refusal was adopted (2026-09-24): **0 of 133 corpus
graphs** use one name at two arities, so it costs the corpus nothing. Seven
names are used at different arities in *different* graphs, which violates
nothing at all — an alphabet is per-graph.

F is always empty: none of the three linear forms has function-symbol syntax.

#### `derive_rho(graph: 'RelationalGraphWithCuts') -> frozendict.frozendict`

Read ρ — each vertex to its constant label, or None if it is a line.

#### `with_alphabet_and_rho(graph: 'RelationalGraphWithCuts') -> 'RelationalGraphWithCuts'`

Return ``graph`` carrying the alphabet and ρ its own ink implies.

One implementation, replacing three. ``_finalize_alphabet_and_rho`` lived in
each of the three parsers, and all three rebuilt the graph from an
**explicit field list** — so each silently dropped every field the list
forgot: ``variable_names``, ``sort``, ``quotation``. That was harmless only
because CGIF and CLIF never set them, and it would have stopped being
harmless the moment the EGIF parser was wired up.

``replace`` is used deliberately: it preserves every field, including the
ones a future field-addition brings. It carries the existing
``hierarchical_index`` across, which is correct **here** because nothing
about the area structure changes — see ``test_hierarchical_index``'s
staleness invariant for when that would not be safe.

---

## egi_io.py

**Path**: `src/egi_io.py`  
**Status**: Protected Core Module

### Module Description

EGI JSON serialization utilities.

Schema produced/consumed matches tools/migrate_corpus_to_egi.py
egi_to_dict, less ``alphabet`` and ``rho``.

**Those two keys were removed from the schema on 2026-09-25**, as the IO half of
the ruling that made them derived rather than stored (egi_core_dau, 2026-09-24).
The argument is the same one, applied one level out: a file is a store, and a
stored copy of a derivable fact is two records of one fact. Keeping the keys
would have been harmless only because load throws them away — which is another
way of saying a hand-edited or hand-written file could carry an alphabet that
disagrees with its own ink and nothing would ever say so.

It loses nothing, and that was measured rather than assumed before the keys
went: of 245 corpus ``.egi.json`` files, 27 carried a stored alphabet, **none**
declared a relation or a constant it did not use, and no stored rho disagreed
with its ink.

What it does NOT settle, and what the keys were never able to settle either: a
UoD's alphabet — the *language* a diachronic discourse is conducted in, which
persists across states where a per-state alphabet cannot (an individual leaving
the sheet is not a word leaving the discourse; Dau's Σ is something a graph is
*over*, Def 12.7/23.1, and his rules hold it fixed). That belongs to the UoD,
not to a snapshot, and no such field exists yet. Emptying this slot is what
keeps it from being mistaken for one. See CLAUDE.md, ``egi_core_dau``.

A file that still carries either key loads correctly and the key is ignored —
required, since ~99k run artifacts under the gitignored ``runs/`` carry them.

### Functions

#### `from_dict(d: 'Dict[str, Any]') -> 'RelationalGraphWithCuts'`

#### `load_egi_json(path: 'str | Path') -> 'RelationalGraphWithCuts'`

#### `save_egi_json(egi: 'RelationalGraphWithCuts', path: 'str | Path') -> 'None'`

#### `to_dict(egi: 'RelationalGraphWithCuts') -> 'Dict[str, Any]'`

---

## egi_transformation_history.py

**Path**: `src/egi_transformation_history.py`  
**Status**: Protected Core Module

### Module Description

EGI Transformation History Data Model

Captures complete transformation sequences with state versioning, enabling:
- Recovery of any historical state
- Viewing transformation sequences between states
- Rollback and branching capabilities
- Provenance tracking for logical reasoning

### Classes

#### `EGITransformationHistory`

Complete transformation history for an EGI with versioning and branching.

Key capabilities:
- State snapshots at each transformation step
- Bidirectional transformation tracking
- Branch management for exploration and alternatives
- Efficient state recovery and sequence viewing
- Provenance tracking for logical reasoning

**Methods**:

- `__init__(self, initial_egi: egi_core_dau.RelationalGraphWithCuts, description: str = 'Initial state')`
  Initialize self.  See help(type(self)) for accurate signature.
- `add_transformation(self, rule_name: str, context: formal_transformation_rules.TransformationContext, result: formal_transformation_rules.TransformationResult, user_annotation: Optional[str] = None) -> str`
  Add a transformation step and create new state.
- `create_branch_from_state(self, source_state_id: str, branch_type: egi_transformation_history.HistoryBranchType = <HistoryBranchType.EXPLORATION: 'exploration'>, description: str = 'New exploration branch') -> str`
  Create a new branch from an existing state.
- `create_exploration_branch(self, description: str) -> str`
  Create a new exploration branch from current state.
- `export_history_data(self) -> Dict[str, Any]`
  Export complete history data for persistence.
- `get_active_branches(self) -> List[egi_transformation_history.HistoryBranch]`
  Get all active (non-merged) branches.
- `get_all_branches(self) -> List[egi_transformation_history.HistoryBranch]`
  Get all branches in the history.
- `get_all_paths_from_root(self, target_state_id: str) -> List[List[str]]`
  Get all paths from root to target state (supports multiple paths in DAG).
- `get_branch_points(self) -> List[str]`
  Get all branch point state IDs.
- `get_child_states(self, state_id: str) -> List[str]`
  Get all immediate child states (direct descendants in DAG).
- `get_current_state(self) -> egi_transformation_history.StateSnapshot`
  Get the current state.
- `get_dag_statistics(self) -> Dict[str, Any]`
  Get statistics about the DAG structure.
- `get_history_statistics(self) -> Dict[str, Any]`
  Get statistics about the transformation history.
- `get_state(self, state_id: str) -> Optional[egi_transformation_history.StateSnapshot]`
  Get a specific state snapshot.
- `get_transformation_sequence(self, from_state_id: str, to_state_id: str) -> egi_transformation_history.TransformationSequence`
  Get the sequence of transformations between two states using BFS.
- `is_branch_point(self, state_id: str) -> bool`
  Check if a state is a branch point (has multiple outgoing edges).
- `rollback_to_state(self, target_state_id: str, create_branch: bool = True) -> bool`
  Rollback to a previous state, optionally creating a branch.

#### `HistoryBranch`

A branch in the transformation history tree.

**Methods**:

- `__init__(self, branch_id: str, branch_type: egi_transformation_history.HistoryBranchType, parent_state_id: str, created_timestamp: datetime.datetime, description: str, is_active: bool = True, metadata: frozendict.frozendict[str, typing.Any] = <factory>) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `HistoryBranchType`

Type of branching in transformation history.

#### `LogicalProvenance`

Captures the logical reasoning and rule citations for a transformation.

**Methods**:

- `__init__(self, rule_citation: str, logical_equivalence: str, semantic_interpretation: str, proof_obligations: List[str] = <factory>, domain_assumptions: List[str] = <factory>, ontological_commitments: List[str] = <factory>) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `StateSnapshot`

Immutable snapshot of an EGI state with domain model integration.

**Methods**:

- `__init__(self, state_id: str, egi: egi_core_dau.RelationalGraphWithCuts, timestamp: datetime.datetime, step_number: int, description: str, domain_model: Optional[Any] = None, active_domain_contexts: Set[str] = <factory>, linear_forms: Dict[str, str] = <factory>, diagram_metadata: Dict[str, Any] = <factory>, natural_language_summary: Optional[str] = None, metadata: frozendict.frozendict[str, typing.Any] = <factory>) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__post_init__(self)`
- `__repr__(self)`
  Return repr(self).

#### `TransformationSequence`

A sequence of transformation steps between two states.

**Methods**:

- `__init__(self, from_state_id: str, to_state_id: str, steps: List[egi_transformation_history.TransformationStep], total_steps: int, is_valid_path: bool, logical_summary: Optional[str] = None) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `TransformationStatus`

Status of a transformation step.

#### `TransformationStep`

Record of a single transformation step with rich semantic context.

**Methods**:

- `__init__(self, step_id: str, rule_name: str, from_state_id: str, to_state_id: str, context: formal_transformation_rules.TransformationContext, result: formal_transformation_rules.TransformationResult, timestamp: datetime.datetime, status: egi_transformation_history.TransformationStatus, logical_provenance: Optional[egi_transformation_history.LogicalProvenance] = None, affected_domain_contexts: Set[str] = <factory>, natural_language_description: Optional[str] = None, user_annotation: Optional[str] = None, author_id: Optional[str] = None, reviewer_ids: Set[str] = <factory>, approval_status: Optional[str] = None, metadata: frozendict.frozendict[str, typing.Any] = <factory>) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

---

## formal_transformation_rules.py

**Path**: `src/formal_transformation_rules.py`  
**Status**: Protected Core Module

### Module Description

Formal EG transformation rules implementing precise Peirce-Dau formalism.
Each rule has clear preconditions, transformations, and postconditions.

### Classes

#### `ConstantExistenceRule`

Dau Def 24.10, Existence of Constants Rule (p.269): "Let C be a
constant name. In each context c, we may add a fresh vertex v with
ρ(v) = C. Vice versa, if v is an isolated vertex with ρ(v) = C v may be
erased from c." An equivalence in any context: a name always denotes.

One rule, two directions, told apart by what is named. A selected vertex
is the erasure. Nothing selected is the insertion, into ``target_area``,
of the constant whose bare name arrives as ``insertion_egif`` — the
engine's one channel for a rule's content; EGIF itself cannot write an
isolated constant.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply the transformation rule to create a new EGI.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Check if the rule can be applied in the given context.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `ConstantIdentityRule`

Dau Def 24.10, Constant Identity Rule (p.269), with the text the
author ruled on 2026-11-25 (the print carries "(ve, vf)" and "into d"
over from the rule above it): "Let C ∈ C be a constant name. Let v, w be
vertices with ρ(v) = ρ(w) = C. Let c be a context with c ≤ ctx(v) and
c ≤ ctx(w). Then arbitrary identity-links id with ν(id) = (v, w) may be
inserted into c or erased from c." An equivalence in any context.

Two selected vertices and ``target_area`` (c) is the insertion; one
selected identity link is the erasure. The link is scribed from the
vertex whose id sorts first — the rule is symmetric in v and w, and the
choice must be the graph's, not a set's iteration order.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply the transformation rule to create a new EGI.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Check if the rule can be applied in the given context.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `DeiterationRule`

IT- (Dau §14.4): Deiteration Rule.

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

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply IT- by erasing the selected (iterated) subgraph.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  IT- requires a selected subgraph to delete if there is an identical
- `find_originals(self, egi, selected, area, *, joined: bool = False)`
  The originals ``selected`` — standing in ``area``, every cut's
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).
- `is_valid(self, egi: egi_core_dau.RelationalGraphWithCuts, selected_subgraph: FrozenSet[str]) -> bool`
  Check if deiteration is valid for the selected subgraph.
- `why_no_original(self, egi, selected, area) -> str`
  The refusal for a candidate ``find_originals`` finds nothing for.

#### `DoubleCutErasureRule`

DC- (Dau §14.3): Double Cut Erasure Rule.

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

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply DC- by removing the outer and inner cuts, merging contents upward.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  DC- requires identifying a subgraph that has a single cut enclosing
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `DoubleCutInsertionRule`

DC+ (Dau §14.3): Double Cut Insertion Rule.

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

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply DC+ by inserting a pair of nested cuts around the selected elements.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  DC+ can be applied in any area to enclose a subgraph (including empty),
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `EdgeInsertionRule`

Dau Def 15.2, inserting an edge (p.163). Erasing an edge e from ctx(e)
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
a vertex of its own is not this rule — insert the vertex first.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply the transformation rule to create a new EGI.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Check if the rule can be applied in the given context.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `ErasureRule`

ERA (Dau §14.1): Erasure Rule.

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

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply ERA by removing the closed subgraph from the positive area.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  ERA requires a positively-enclosed area and a CLOSED subgraph therein to erase.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `FormalTransformationEngine`

Engine for applying formal EG transformation rules.

**Methods**:

- `__init__(self)`
  Initialize self.  See help(type(self)) for accurate signature.
- `apply_rule(self, rule_name: str, source_egi: egi_core_dau.RelationalGraphWithCuts, target_area: str, selected_subgraph: FrozenSet[str], insertion_egif: Optional[str] = None, links: Tuple[Tuple[str, str], ...] = (), edge_vertices: Tuple[str, ...] = ()) -> formal_transformation_rules.TransformationResult`
  Apply a transformation rule to an EGI.
- `describe_rule(self, rule_name: str) -> str`
  Get description of a transformation rule.
- `get_available_rules(self) -> List[str]`
  Get list of available transformation rules.

#### `FormalTransformationRule`

Abstract base class for formal EG transformation rules.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply the transformation rule to create a new EGI.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Check if the rule can be applied in the given context.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `HeavyDotInsertionRule`

Dau Def 15.2, inserting a vertex (p.162, 163): "An isolated vertex may
be inserted in arbitrary contexts." The vertex is generic, has no edge and
stands in the target area. An equivalence, and not an insertion in the
one-way sense of INS: a heavy dot alone says that something exists.

Until 2026-11-27 this refused every positive context, the sheet included
(the calculus suite's ``heavy-dot-negative-only``), and gave every vertex
it inserted the id ``heavy_dot_vertex``, so a second insertion into the
same area reported success and added nothing. Erasing the vertex is
``VertexErasureRule``.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Add one fresh generic vertex to the target area.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Any context of the graph, by Dau; not a quotation area, by B-min.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `IdentityOrientationRule`

Dau Def 12.14 (p.137), changing the orientation of an identity-edge:
"Let e ∈ E^id be an identity-edge with ν(e) = (v1, v2) … ν′(e) = (v2, v1)."
One of the three transformation rules for ligatures; an equivalence in any
context, with no condition but that e be an identity edge.

One selected edge; no target. New 2026-11-29 (the author's ruling R20): the
identity edge an iteration adds runs from the copy to the vertex already
there (Def 15.2, p.164), and the edge a split scribes runs from the old
vertex to the new (Def 16.6, p.173), so ``derived_rules.deiterate_joined``
turns the split's edge before it deiterates. Reached by ``apply_rule``
only: the protocol and both web routes do not offer it. Nothing of the
quotation apparatus is turned.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply the transformation rule to create a new EGI.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Check if the rule can be applied in the given context.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `InsertionRule`

INS (Dau §14.2): Insertion Rule.

Any closed graph may be inserted into a negatively-enclosed area (odd
nesting depth).  Logically this corresponds to weakening inside a
negation, which is truth-preserving.

Preconditions (Dau §14.2):
    - The target area must have negative polarity (odd nesting depth).
    - The subgraph to insert must be *closed* per Dau's definition: no
      edge in the subgraph has an endpoint outside the subgraph.

Result: the closed subgraph (and any vertices needed to make it closed)
is added to the negative target area.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply INS by adding the specified closed subgraph to the negative area.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  INS requires a CLOSED graph to insert and a negatively-enclosed area to insert it.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `IterationRule`

IT+ (Dau Def 15.2, p.162, 164): Iteration Rule.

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

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply IT+ by deep-copying the selected subgraph into the target area.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  IT+ requires:
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `hooks_an_outer_line(egi, selected, source_area) -> bool`
  Whether an edge the selection brings — one named, or one inside a
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `TransformationContext`

Context information for applying a transformation.

**Methods**:

- `__init__(self, source_egi: egi_core_dau.RelationalGraphWithCuts, target_area: str, selected_subgraph: FrozenSet[str], area_polarity: egi_core_dau.AreaPolarity, nesting_depth: int, enclose_empty: bool = False, insertion_egif: Optional[str] = None, links: Tuple[Tuple[str, str], ...] = (), edge_vertices: Tuple[str, ...] = ()) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `TransformationResult`

Result of applying a transformation rule.

**Methods**:

- `__init__(self, success: bool, result_egi: Optional[egi_core_dau.RelationalGraphWithCuts], error_message: Optional[str], changes_made: Dict[str, Any]) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `VertexErasureRule`

Dau Def 15.2, erasing a vertex (p.162, 163): "An isolated vertex may be
erased from arbitrary contexts." An equivalence, with no polarity
condition — unlike ERA, which is the positive-context rule and was this
engine's only way to erase a vertex until 2026-11-26.

The vertex named is the whole move. One with edges is refused, and the
refusal says which edges stand in the way: erasing them is ERA's business
(a positive context) and is a separate step. A constant vertex is refused
too and sent to CONSTANT_EXISTENCE, the rule Def 24.10 (p.269) gives for
a vertex "with ρ(v) = C".

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply the transformation rule to create a new EGI.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Check if the rule can be applied in the given context.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `VertexIterationRule`

Dau Def 15.2, iteration, second clause (p.162): "If v ∈ V is a vertex,
and if c ≤ ctx(v) is a cut, then a new vertex w and an identity edge
between v and w may be inserted into c." An equivalence in any context;
the author ruled it a rule in its own right on 2026-11-25 (R2, option A).

One selected vertex and ``target_area`` (the cut c). The new vertex is
generic, and the identity edge runs from v to it. This is the only rule
that carries a line standing above a cut into that cut, and so the first
step of ``derived_rules.iterate_and_join`` into a deeper area. Its inverse
is a merge of w into v (Def 16.6, p.174).

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply the transformation rule to create a new EGI.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Check if the rule can be applied in the given context.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

### Functions

#### `create_test_egi() -> egi_core_dau.RelationalGraphWithCuts`

Create a test EGI for demonstration purposes.

#### `demonstrate_transformation_rules()`

Demonstrate each transformation rule with test sequences.

---

## graph_isomorphism_engine.py

**Path**: `src/graph_isomorphism_engine.py`  
**Status**: Protected Core Module

### Module Description

Graph Isomorphism Engine for Existential Graphs

This module provides comprehensive graph isomorphism testing for EGI structures,
serving as the foundation for:
1. IT- (deiteration) transformation validation
2. Endoporeutic Game proof verification
3. General structural equivalence checking

Implementation uses NetworkX VF2 (Vento-Foggia) algorithm, which is polynomial
in the number of nodes in practice — replacing the previous O(n!) enumeration.

EGI subgraphs are encoded as NetworkX MultiDiGraphs:
  - Vertices     → nodes with ntype='v', label, is_generic
  - Edges (n-ary)→ nodes with ntype='e', rel, arity
  - Cuts         → nodes with ntype='c'
  - ν(e, pos)=v  → MultiDiGraph edge e→v with etype='nu', pos=pos
  - area(c) ∋ x  → MultiDiGraph edge c→x with etype='contains'

### Classes

#### `GraphIsomorphismEngine`

Engine for testing structural isomorphism between EGI subgraphs.

Uses NetworkX VF2 (polynomial) instead of O(n!) permutation enumeration.

Implements Dau's requirements for structural identity:
- Vertex identity: same label and generic status
- Edge identity: same relation name (κ) and ordered vertex sequence (ν)
- Cut identity: same containment structure recursively

**Methods**:

- `find_isomorphic_subgraphs(self, egi: egi_core_dau.RelationalGraphWithCuts, target_subgraph: FrozenSet[str], search_areas: List[str], *, disjoint: bool = False) -> List[Tuple[str, FrozenSet[str], graph_isomorphism_engine.IsomorphismMapping]]`
  Find all subgraphs isomorphic to target_subgraph within specified areas.
- `test_cross_egi_isomorphism(self, egi1: egi_core_dau.RelationalGraphWithCuts, subgraph1: FrozenSet[str], egi2: egi_core_dau.RelationalGraphWithCuts, subgraph2: FrozenSet[str]) -> graph_isomorphism_engine.IsomorphismResult`
  Test isomorphism between subgraphs in different EGIs.
- `test_subgraph_isomorphism(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph1: FrozenSet[str], subgraph2: FrozenSet[str]) -> graph_isomorphism_engine.IsomorphismResult`
  Test if two subgraphs within the same EGI are structurally isomorphic.

#### `IsomorphismMapping`

Complete mapping between two isomorphic subgraphs.

**Methods**:

- `__init__(self, vertex_mapping: Dict[str, str], edge_mapping: Dict[str, str], cut_mapping: Dict[str, str]) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `IsomorphismResult`

Result of isomorphism testing.

**Methods**:

- `__init__(self, is_isomorphic: bool, mapping: Optional[graph_isomorphism_engine.IsomorphismMapping], reason: Optional[str]) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `IsomorphismValidator`

High-level validator for common isomorphism testing scenarios.
Provides convenient interfaces for IT- and Endoporeutic Game use cases.

**Methods**:

- `__init__(self)`
  Initialize self.  See help(type(self)) for accurate signature.
- `validate_deiteration_candidate(self, egi: egi_core_dau.RelationalGraphWithCuts, target_subgraph: FrozenSet[str], target_area: str, nesting_hierarchy: List[str]) -> Tuple[bool, Optional[str]]`
  Validate IT- deiteration by finding isomorphic subgraph in nesting hierarchy.
- `validate_endoporeutic_claim(self, domain_egi: egi_core_dau.RelationalGraphWithCuts, claim_egi: egi_core_dau.RelationalGraphWithCuts, domain_subgraph: FrozenSet[str], claim_subgraph: FrozenSet[str]) -> Tuple[bool, Optional[graph_isomorphism_engine.IsomorphismMapping]]`
  Validate Endoporeutic Game claim by testing cross-EGI isomorphism.

---

## hierarchical_index.py

**Path**: `src/hierarchical_index.py`  
**Status**: Protected Core Module

### Module Description

Hierarchical index for EGI cut nesting relationships.

This provides efficient O(1) lookup of nesting levels and containment relationships
that are fundamental to EGI logical semantics, not just spatial representation.
The hierarchical structure is core to transformation rules like IT+/IT-.

### Classes

#### `HierarchicalIndex`

Efficient hierarchical index for EGI cut nesting relationships.

This is integral to EGI logic for:
- Polarity calculation (positive/negative areas)
- Transformation rule validation (IT+/IT- nesting requirements)
- Containment queries for logical operations

**Methods**:

- `__init__(self)`
  Initialize self.  See help(type(self)) for accurate signature.
- `add_area(self, area_id: str, parent_area: Optional[str] = None) -> bool`
  Add an area to the hierarchical index.
- `get_ancestors(self, area_id: str) -> List[str]`
  Get all ancestors from area to sheet. Returns path from area to sheet.
- `get_areas_at_level(self, level: int) -> List[str]`
  Get all areas at a specific nesting level.
- `get_children(self, area_id: str) -> Set[str]`
  Get direct children of an area. O(1) lookup.
- `get_negative_areas(self) -> List[str]`
  Get all negative polarity areas.
- `get_nesting_level(self, area_id: str) -> Optional[int]`
  Get the nesting level of an area. O(1) lookup.
- `get_parent(self, area_id: str) -> Optional[str]`
  Get the parent area of an area. O(1) lookup.
- `get_polarity(self, area_id: str) -> Optional[str]`
  Get the polarity of an area. O(1) lookup.
- `get_positive_areas(self) -> List[str]`
  Get all positive polarity areas.
- `get_statistics(self) -> Dict[str, <built-in function any>]`
  Get statistics about the hierarchical index.
- `is_ancestor(self, ancestor_id: str, descendant_id: str) -> bool`
  Check if ancestor_id is an ancestor of descendant_id.
- `remove_area(self, area_id: str) -> bool`
  Remove an area and update parent's children.
- `validate_containment(self, container_id: str, contained_id: str) -> bool`
  Validate that container can contain the contained area.

#### `NestingInfo`

Information about an area's position in the nesting hierarchy.

**Methods**:

- `__init__(self, area_id: str, nesting_level: int, parent_area: Optional[str], child_areas: FrozenSet[str]) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__post_init__(self) -> None`
- `__repr__(self)`
  Return repr(self).

---

## ligature_manipulation_rules.py

**Path**: `src/ligature_manipulation_rules.py`  
**Status**: Protected Core Module

### Module Description

Chapter 16 Ligature Manipulation Rules implementing Dau's formalism.
These rules allow rearranging ligatures while preserving logical meaning.

### Classes

#### `ExtendRestrictLigatureRule`

Lemma 16.2: Extending or Restricting a Ligature in a Context
Allows adding new identity networks to existing ligatures.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply ligature extension by adding new identity network.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Requires a vertex on an existing ligature and specification of new identity network.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `LigatureManipulationEngine`

Engine for applying ligature manipulation rules from Dau Chapter 16.

**Methods**:

- `__init__(self)`
  Initialize self.  See help(type(self)) for accurate signature.
- `apply_rule(self, rule_name: str, source_egi: egi_core_dau.RelationalGraphWithCuts, target_area: str, selected_subgraph: FrozenSet[str]) -> formal_transformation_rules.TransformationResult`
  Apply a ligature manipulation rule to an EGI.
- `describe_rule(self, rule_name: str) -> str`
  Get description of a ligature manipulation rule.
- `get_available_rules(self) -> List[str]`
  Get list of available ligature manipulation rules.

#### `LigatureRearrangementRule`

Definition 16.4: Rearranging Ligatures in a Context
Replaces ligature (W,F) with new ligature (W',F') in same context.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply Dau Definition 16.4 ligature rearrangement.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Requires selection of ligature vertices and specification of new structure.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `MoveBranchesAlongLigatureRule`

Lemma 16.1: Moving Branches along a Ligature in a Context
Allows repositioning vertices along the same ligature while preserving identity.

The selection is an unordered pair and Θ is symmetric (Def 15.1, p.161),
so the lemma licenses the move when a hook on EITHER vertex qualifies.
``_move_to_make`` settles which vertex is v_a: the first in canonical
order that carries a hook the lemma lets move. Until 2026-11-28 only the
first in canonical order was asked, and the rule refused where the other
vertex had the hook (the calculus suite's
``move-branches-tries-one-direction-only``).

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply branch moving by repositioning vertex on ligature.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Requires two vertices on the same ligature in the same context.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

#### `RetractLigatureRule`

Lemma 16.3: Retracting a Ligature in a Context
Collapses an entire ligature (W,F) to a single vertex w0.

**Methods**:

- `apply_transformation(self, context: formal_transformation_rules.TransformationContext) -> formal_transformation_rules.TransformationResult`
  Apply ligature retraction by collapsing to single vertex.
- `calculate_area_polarity(self, egi: egi_core_dau.RelationalGraphWithCuts, area_id: str) -> Tuple[egi_core_dau.AreaPolarity, int]`
  Calculate the polarity and nesting depth of an area.
- `check_preconditions(self, context: formal_transformation_rules.TransformationContext) -> Tuple[bool, Optional[str]]`
  Requires selection of ligature vertices and specification of target vertex.
- `get_rule_name(self) -> str`
  Get the name of this transformation rule.
- `is_closed_subgraph(self, egi: egi_core_dau.RelationalGraphWithCuts, subgraph: FrozenSet[str]) -> bool`
  Check if subgraph is closed per Dau's Definition (no external connections).

### Functions

#### `demonstrate_ligature_manipulation()`

Demonstrate ligature manipulation rules.

---

## natural_layout.py

**Path**: `src/natural_layout.py`  
**Status**: Protected Core Module

### Module Description

Natural layout — the coordinate-free, projection-independent structure
that any faithful drawing of an EGI must realize.

This is the "own the dimensionality" layer (see
``docs/LINEAR_GRAPHICAL_CORRESPONDENCE.md`` §3.1–§3.2 natural vs.
projected representation, and the project memory
``project-render-as-projection-own-dimensionality``).  It holds the
facts that are invariant across *any* projection — 2-D SVG today, 3-D
or Peirce's verso later — and therefore must hold no coordinates,
distances, or orderings.

What it commits to (the starting set):

- the cut-containment tree (``cut_parent``);
- each vertex/edge's area (``element_area``);
- per-ligature **required crossing-sequence**: the ordered cuts whose
  boundary a ligature segment must cross, derived from the unique
  area-tree path between the predicate's area and the vertex's area;
- predicate–vertex incidence with argument order (``port_index``).

The required-crossing-sequence is the rigorous, projection-independent
form of §3.3 *identity fidelity* ("the ligature passes through exactly
the areas given by the ``area`` mapping of its members, and no
others"): stated in terms of boundary **crossings** rather than area
**membership**, which is what makes it checkable as a crossing-multiset
equality against any projection.

DIMENSION-FREE DISCIPLINE: this module must never import ``Point`` /
``BoundingBox`` (``layout_dto``) or any geometry.  A projection (e.g.
``elk_layout_engine``) consumes a ``NaturalLayout`` and *realizes* it
into coordinates; a checker compares a realized drawing's actual
crossings against the required ones.  Keeping geometry out of here is
what makes a future 3-D projection additive rather than a rewrite.
``tests/test_natural_layout.py`` enforces the no-geometry-import rule.

### Classes

#### `NaturalLayout`

Projection-independent layout structure for an EGI.

Coordinate-free by construction.  A projection realizes it into a
``LayoutDTO``; ``natural_layout_check`` (or a strengthened
``correspondence_attestation``) verifies a realization against it.

**Methods**:

- `__init__(self, sheet: str, cut_parent: Dict[str, str], element_area: Dict[str, str], ligatures: Tuple[natural_layout.NaturalLigature, ...]) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).
- `required_crossings(self, predicate_id: str, vertex_id: str, port_index: int) -> Optional[Tuple[str, ...]]`
  Required crossing-sequence for one incidence, or None if absent.

#### `NaturalLigature`

One predicate→vertex incidence and the cuts its line must cross.

``required_crossings`` is the ordered tuple of cut IDs whose
boundary the connecting ligature segment must cross exactly once, as
the curve travels from the predicate (outward to the meet) and then
inward to the vertex.  Empty when predicate and vertex share an area.

**Methods**:

- `__init__(self, predicate_id: str, vertex_id: str, port_index: int, required_crossings: Tuple[str, ...]) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

### Functions

#### `authorized_crossings(pred_area: Optional[str], vert_area: Optional[str], parent_map: Dict[str, str]) -> Tuple[str, ...]`

Ordered cuts whose boundary a ligature from ``pred_area`` to
``vert_area`` must cross.

These are exactly the cuts on the unique area-tree path between the
two areas, *excluding* their lowest common ancestor (you do not
cross the meet's boundary).  Order follows the curve: outward from
the predicate's area to just below the meet, then inward from just
below the meet down to the vertex's area.

Semantic alias for the projection-independent layer.  The
computation itself lives once in ``presentation_ops.crossing_sequence``
(sharing its ``_tree_path`` walk with ``area_chain``); this name is
the projection-independent vocabulary the layout/projection code
consumes.  ``ELKLayoutEngine._authorized_cuts`` delegates here, so
the area-tree walk is computed once, not three times.

#### `natural_layout(egi: egi_core_dau.RelationalGraphWithCuts) -> natural_layout.NaturalLayout`

Build the coordinate-free ``NaturalLayout`` for an EGI.

Pure function of the EGI; no geometry, no layout engine.  One
``NaturalLigature`` per (predicate, argument-position) incidence in
``ν`` — matching how ``LigaturePath`` is keyed, so a realization can
be compared one-to-one.

---

## presentation_ops.py

**Path**: `src/presentation_ops.py`  
**Status**: Protected Core Module

### Module Description

Presentation-only (regime-3) operations over a (EGI, LayoutDTO) pair.

This module implements the closed algebra over the projection that
docs/LINEAR_GRAPHICAL_CORRESPONDENCE.md §4.3 and §5.5 require: a user
may freely reposition a vertex, reshape a cut, or reroute a ligature
*as long as* the EGI is untouched and the resulting drawing remains in
correspondence with it.

The operations exposed here — ``move_vertex``, ``move_predicate``,
``reshape_cut``, ``move_cut``, ``reroute_ligature`` — take an EGI and a
LayoutDTO and return a *new* LayoutDTO.  They never mutate the EGI.  They
refuse (by raising ``Regime3Violation``) any proposal that would cross a
regime boundary:

- a vertex / predicate translation that would push the element outside its
  current area;
- a cut reshape that would change which elements are geometrically
  inside the cut (the §5.5 interior-preservation rule);
- a cut *move* (rigid translation of the cut and everything it contains)
  that would leave its parent area, absorb a non-descendant element, or
  overlap a non-descendant cut;
- a ligature reroute whose new interior points or segment midpoints
  would leave the area chain between predicate-area and vertex-area
  (changes W-realisation).

These refusals are the "structural impossibility of regime-3 abuse"
from §5.5: an ill-defined operation is not detected after the fact, it
is refused at the API surface.

Four area-topology helpers are also exposed publicly:

- ``element_area`` — inverse of ``egi.area``: element_id -> area_id
- ``cut_parents`` — area-tree parent map: cut_id -> enclosing area_id
- ``area_chain`` — set of areas on the path between two areas in the
  area tree (inclusive of endpoints and LCA)
- ``deepest_containing_cut`` — deepest-by-depth cut whose bounds
  strictly contain a point; returns ``egi.sheet`` if none.

These are duplicated across several test files today (correspondence
invariant tests, ELK ligature edge-case tests).  Consolidating them
here gives both this module and future runtime-assertion work a
canonical home.

### Classes

#### `Regime3Violation`

Raised when a proposed regime-3 op would cross a regime boundary.

A regime-3 operation is, by definition, one whose effect on the
(EGI, projection) pair is restricted to the projection component.
A proposal that would change area membership, alter the W-partition
on the drawing, or otherwise touch structural data is not a
regime-3 op — it is refused at the API surface.

### Functions

#### `area_chain(a: str, b: str, parent_map: Dict[str, str]) -> Set[str]`

Return the set of areas on the path from ``a`` to ``b`` in the area tree.

The path goes a -> ancestors -> LCA -> ... -> b.  Both endpoints
and the LCA are included.  ``parent_map.get(sheet)`` is None — the
sheet is the tree's root.

Derived from the shared ``_tree_path`` walk (see
``crossing_sequence`` for the boundary-crossing counterpart).

#### `bounds_in_cut(inner: layout_dto.BoundingBox, outer: layout_dto.BoundingBox, shape, corner_radius: float = 0.0, boundary: Optional[Sequence[layout_dto.Point]] = None) -> bool`

Whether the whole ``inner`` box lies inside the cut ``outer`` as drawn —
every corner of ``inner`` inside ``outer``'s drawn shape (the literal
``boundary`` polyline when given, else inscribed ellipse / rounded rectangle /
box).

#### `box_intrudes_cut(box: layout_dto.BoundingBox, bounds: layout_dto.BoundingBox, shape, corner_radius: float = 0.0) -> bool`

Whether any part of ``box`` lies inside the cut ``bounds`` as drawn — used to
forbid a label box from dipping into a cut that is *not* its container (the box
analogue of the ligature "enters forbidden cut" check).  True if any corner of
``box`` is inside the cut, or any corner of the cut's bounds is inside ``box``
(the box engulfing part of the cut).  This catches every straddle where a corner
crosses the boundary; a pure cross-overlap with no corner inside either is not a
case the engine produces for axis-aligned label boxes.

#### `boxes_overlap(a: layout_dto.BoundingBox, b: layout_dto.BoundingBox) -> bool`

True iff two axis-aligned boxes share a positive-area region.  Boxes that
merely abut along an edge or touch at a corner do *not* overlap — text that just
touches is still legible; only genuine area overlap is occlusion.

#### `count_boundary_crossings(points, rect: layout_dto.BoundingBox) -> int`

Number of times a polyline crosses the boundary of an AABB.

A convex rectangle bounds each straight segment to 0/1/2 boundary
crossings: 1 when its endpoints straddle the boundary, else 0 unless
the segment passes clean through (then 2).  This is the projection
geometry behind the crossing-multiset form of §3.3 identity
fidelity — for an authorized cut the count must be 1 (net once), for
an unauthorized cut 0 (the line must not enter it at all).

#### `count_cut_crossings(points, bounds: layout_dto.BoundingBox, shape, corner_radius: float = 0.0, boundary: Optional[Sequence[layout_dto.Point]] = None) -> int`

Number of times a polyline crosses the cut boundary as the style draws it.
When the cut's literal ``boundary`` polyline is supplied (Phase 4), count
crossings of the actual drawn curve (``polyline_polygon_crossings``); otherwise
the analytic drawn shape — inscribed ellipse for an oval/circle, rounded
rectangle (with ``corner_radius``) for a Dau box, plain box when 0.

The crossing-multiset form of §3.3 reads off the *drawn* curve, so this consumes
the same boundary as Phase 1's containment (``point_in_cut``): a ligature that
clips a rounded-away corner is counted exactly as the eye sees it — not as a
spurious entry into the cut (`docs/EXACT_CORRESPONDENCE.md` Phase 2).
``corner_radius`` defaults to 0; callers with the style pass
``style.cut_corner_radius``.

#### `crossing_sequence(pred_area: Optional[str], vert_area: Optional[str], parent_map: Dict[str, str]) -> Tuple[str, ...]`

Ordered cuts whose boundary a ligature must cross, from
``pred_area`` outward to the meet then inward to ``vert_area``.

The projection-independent crossing structure: the cuts on the
area-tree path *excluding* the lowest common ancestor (whose
boundary is occupied, not crossed).  Empty for same-area
incidences.  This is the single authoritative computation;
``natural_layout.authorized_crossings`` is a semantic alias for the
projection-independent layer, and ``ELKLayoutEngine._authorized_cuts``
consumes it (as a set) for obstacle determination — so the walk is
computed once, not three times.

#### `cut_boundary(bounds: layout_dto.BoundingBox, shape, corner_radius: float = 0.0, wobble_amplitude: float = 0.0, seed=None, samples: int = 96) -> Tuple[layout_dto.Point, ...]`

The closed polyline of a cut's **drawn** boundary — the single source of
truth for "what the cut is" as a curve.  Oval/circle → (optionally wobbled)
inscribed ellipse; otherwise the rounded rectangle (`corner_radius`).  The
points are in DTO coordinates and the polygon is implicitly closed (last → first).

#### `cut_parents(egi: egi_core_dau.RelationalGraphWithCuts) -> Dict[str, str]`

Area-tree parent map: each cut ID -> the area that encloses it.

The sheet has no parent and is omitted from the result.

#### `deepest_containing_cut(point: layout_dto.Point, dto: layout_dto.LayoutDTO, egi: egi_core_dau.RelationalGraphWithCuts, parent_map: Optional[Dict[str, str]] = None) -> str`

Deepest-by-depth cut whose bounds strictly contain ``point``.

Strict bounds (< not ≤) treat boundary-tangent points as outside
the cut — important because routing intentionally runs along the
outside edge of unauthorized cuts and we don't want to confuse
those with violations.

Returns ``egi.sheet`` if no cut strictly contains the point.

#### `element_area(egi: egi_core_dau.RelationalGraphWithCuts) -> Dict[str, str]`

Inverse of ``egi.area``: each vertex and edge ID -> its area ID.

Cuts are omitted (they *are* areas; their parent area is in
``cut_parents``).

#### `move_cut(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO, cut_id: str, dx: float, dy: float) -> layout_dto.LayoutDTO`

Rigidly translate a cut **and everything it contains** by ``(dx, dy)``.

Unlike ``reshape_cut`` (which moves one boundary and must preserve which
elements are inside) a *move* slides the whole subtree together — the cut's
bounds, every descendant cut's bounds, the vertices and predicates in its
descendant areas, and the ligature points that ride inside it.  Because the
contents move with the boundary, interior membership is preserved by
construction; the structural risk is only at the cut's *own* boundary.

Raises ``Regime3Violation`` if the translated cut would:
  - leave its parent area (translated outer bounds no longer fit inside the
    parent cut's bounds) — a change of nesting depth, not regime-3;
  - absorb a non-descendant vertex/predicate (one that didn't move would
    fall inside the translated bounds);
  - overlap a non-descendant cut.

A line of identity that *crosses* the cut boundary keeps its outside
endpoint fixed and its inside endpoint translated, so the crossing is
preserved; the §3.3 attestation backstops the stretched segment.

#### `move_predicate(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO, predicate_id: str, dx: float, dy: float) -> layout_dto.LayoutDTO`

Translate a predicate (edge / relation label) by ``(dx, dy)`` and
cascade to its ligature predicate-side endpoints.

A relation's *drawn position* carries no logic: where the label ``P`` sits
is pure presentation, so long as it stays in its EGI area and its incident
identity lines keep their endpoints attached.  This is the predicate-side
twin of ``move_vertex`` — every ``LigaturePath`` with
``predicate_id == predicate_id`` has its predicate-side endpoint
(``points[0]``, the hook on the predicate's box) translated by the same
``(dx, dy)`` so the line follows the label, while the vertex-side endpoint
stays pinned.

Raises ``Regime3Violation`` if:
  - ``predicate_id`` is not in ``dto.predicate_positions``;
  - the predicate's area is a cut and the translated position would fall
    outside ``dto.cut_bounds[area]`` (a silent area change, not regime-3).

As with ``move_vertex`` the explicit guard is area-containment of the
predicate's anchor point; a stretched first segment that would mis-cross a
cut is caught by the §3.3 attestation backstop at the service boundary.

#### `move_vertex(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO, vertex_id: str, dx: float, dy: float) -> layout_dto.LayoutDTO`

Translate a vertex by ``(dx, dy)`` and cascade to ligature endpoints.

The vertex's new position must remain inside the cut bounds of its
EGI area (if its area is a cut; sheet vertices have no bounds
constraint).  Every LigaturePath with ``vertex_id == vertex_id``
has its vertex-side endpoint (``points[-1]``) updated to the new
position, preserving §3.3 identity-endpoint correspondence.

Raises Regime3Violation if:
  - ``vertex_id`` is not in ``dto.vertex_positions``;
  - the vertex's area is a cut and the translated position would
    fall outside ``dto.cut_bounds[area]`` (this would silently
    change area membership — not a regime-3 op).

#### `path_intersects_box(points, box: layout_dto.BoundingBox) -> bool`

True iff a polyline passes through the *open interior* of ``box`` — some
segment has a portion strictly inside, or a vertex strictly inside.  A line
merely touching or running along the border (e.g. a ligature grazing the box's
edge) stays on the boundary and does not count, so a label sitting against a line
is not falsely flagged.  This is the obstacle-test primitive for the deferred
label-aware ligature routing (`docs/EXACT_CORRESPONDENCE.md` Phase 3b).

#### `place_label_boxes(egi, predicate_positions, vertex_positions, ligature_paths, cut_bounds, style, show_vertex_labels=True)`

Global, deterministic, **sibling-aware** placement of every label box — the
single source of truth the renderer draws from and §3.3 attests, so picture and
test never diverge.

``vertex_label_box`` places each label alone (cut-aware but blind to the other
labels), so two long constant labels whose dots sit near each other both default
to the right of their dot and overlap — a genuine text-on-text occlusion whose
appearance flips with parse tie-breaks, the coin-flip that killed run 5
(``runs/RUN_5_LOG.md`` F1⁵).  This pass places all labels *together* so each
avoids the others.

Predicate boxes are anchored (no placement freedom) and enter first as fixed
obstacles.  Vertex/constant labels are then placed **longest-first** (the hardest
to fit claims space early; tie-break by label then id, so two parses agree), each
taking the first candidate direction+distance that

  (1) stays inside its area cut and clear of every non-ancestor cut,
  (2) overlaps no already-placed box, and
  (3) is not struck through by a line of identity it is not incident to

— i.e. the chosen spot satisfies all three §3.3 occlusion clauses by
construction.  Only when *no* candidate fits (a genuinely cramped area the engine
must widen) does it fall back to the freest gap, which §3.3 then flags honestly.

Returns ``{element_id: BoundingBox}`` over edge ids (predicates) and the vertex
ids of labelled vertices.  ``style`` may be ``None``.

#### `point_in_cut(p: layout_dto.Point, bounds: layout_dto.BoundingBox, shape, corner_radius: float = 0.0, boundary: Optional[Sequence[layout_dto.Point]] = None) -> bool`

Whether point ``p`` is inside the cut **as the style draws it**.  When the
cut's literal ``boundary`` polyline is supplied (Phase 4), test point-in-polygon
against it — the exact drawn curve, wobble and all.  Otherwise fall back to the
analytic drawn shape: the inscribed ellipse for an oval/circle, the rounded
rectangle (with ``corner_radius``) for a Dau box, the plain box when 0.

Testing the *drawn* shape (not a bounding-box proxy) is what makes containment
exact (`docs/EXACT_CORRESPONDENCE.md`).  ``corner_radius`` defaults to 0;
callers with the style pass ``style.cut_corner_radius``.

#### `point_in_polygon(p: layout_dto.Point, poly: Sequence[layout_dto.Point]) -> bool`

Ray-casting test: is ``p`` strictly inside the closed polygon ``poly``
(implicitly closed last → first)?  This is the exact reading of "inside the
drawn cut" once the cut is carried as its literal polyline — what the browser's
``isPointInFill`` computes on the same path.

#### `polyline_polygon_crossings(points: Sequence[layout_dto.Point], poly: Sequence[layout_dto.Point]) -> int`

How many times the open polyline ``points`` crosses the closed polygon
boundary ``poly`` — the polygon analogue of ``count_cut_crossings`` for a cut
carried as its literal curve.

#### `predicate_label_box(label: str, center, style) -> layout_dto.BoundingBox`

The axis-aligned **extent** of a predicate's drawn label box, centred on
``center`` (its ``predicate_positions`` anchor).  This is the rectangle the
renderer actually draws (`simple_svg_renderer`): width
``len(label)·char_width + 2·pad_h``, height ``predicate_height + 2·pad_v``.

§3.3 reads a predicate's containment off *this extent*, not the anchor point —
so a label may not straddle a cut boundary (`docs/EXACT_CORRESPONDENCE.md`
Phase 3).  Single source of truth: the renderer draws from this same box, so
test and picture agree.  ``style`` may be ``None`` (defaults are used).

#### `reroute_ligature(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO, predicate_id: str, vertex_id: str, port_index: int, new_interior: Iterable[layout_dto.Point]) -> layout_dto.LayoutDTO`

Replace the interior of a ligature path with ``new_interior``.

Endpoints are pinned: ``new_path.points[0] == old_path.points[0]``
(predicate side) and ``new_path.points[-1] == old_path.points[-1]``
(vertex side).  Moving an endpoint is a different operation —
``move_vertex`` cascades to the vertex-side endpoint; the
predicate-side endpoint is a hook on the predicate's box and is
not user-configurable.

The reroute is regime-3 only if every new interior point AND every
new segment midpoint lies on the area chain between
predicate-area and vertex-area (§3.3 identity-fidelity area-chain
traversal).  A waypoint that wanders into a sibling cut, or a
straight segment that crosses an unauthorized cut, would change
W-realisation — refused.

Raises Regime3Violation if no path matches the (predicate_id,
vertex_id, port_index) key or if any new point/midpoint leaves the
chain.

#### `reshape_cut(egi: egi_core_dau.RelationalGraphWithCuts, dto: layout_dto.LayoutDTO, cut_id: str, new_bounds: layout_dto.BoundingBox) -> layout_dto.LayoutDTO`

Replace ``dto.cut_bounds[cut_id]`` with ``new_bounds``.

The new bounds must preserve interior membership in both
directions (§5.5):

  - every element the EGI says is in ``area[cut_id]`` (or in any
    descendant area) must still be geometrically inside; and
  - no element outside those descendant areas may become
    geometrically inside.

Raises Regime3Violation if either direction fails, or if
``cut_id`` is not in ``dto.cut_bounds``.

#### `resolve_cut_boundaries(dto) -> Dict[str, Optional[Tuple[layout_dto.Point, ...]]]`

Per-cut drawn-boundary polyline to test containment against, or ``None``
where the cut has an analytic drawn shape.  The "boundary of record" shared by
§3.3 and ``eg_reader``:

- a cut **carried as an explicit polyline** (``dto.cut_boundary`` — a human-drawn
  freeform cut, where the polyline *is* the cut, with no analytic shape behind
  it) → that polyline, tested point-in-polygon;
- any cut from the analytic engines (inscribed ellipse / rounded rectangle) →
  ``None``: ``point_in_cut`` reads the exact drawn shape from ``cut_bounds`` +
  style.  (The hand-drawn *wobble* is a stroke-only cosmetic flourish applied at
  render time and capped within the containment margin — see ``render_geometry``;
  it is deliberately not part of the attested geometry, so it is not resolved
  here.)

#### `vertex_label_box(label, center, style, ligature_paths=(), vertex_id=None, egi=None, cut_bounds=None) -> layout_dto.BoundingBox`

The axis-aligned **extent** of a vertex/constant label, placed adjacent to
its dot.  The preferred direction is the *freest* angular gap between the lines
of identity incident to the vertex (so the label never sits on a ligature it is
incident to), defaulting to the right of the dot when no incident line leaves
eastward.

**Single-box placement** (cut-aware, sibling-*blind*).  This is the per-vertex
primitive the layout engine / clockwise reader use as a soft-obstacle estimate.
When ``egi`` and ``cut_bounds`` are supplied, the preferred direction is only
taken if the resulting box stays wholly inside the vertex's area cut and clear
of every non-ancestor cut; otherwise the freest direction is tried, then the
four cardinals, and the first that fits is used, falling back to the freest gap.

The authoritative, **sibling-aware** placement the renderer draws and §3.3
attests is ``place_label_boxes`` (which builds on these same primitives so the
two never diverge); this function is unchanged so its existing callers keep
identical geometry.  ``style`` may be ``None`` (defaults used); the width is a
faithful font-size estimate, not pixel-exact.

---

## rule_interaction.py

**Path**: `src/rule_interaction.py`  
**Status**: Protected Core Module

### Module Description

Rule Interaction Protocol — headless, platform-independent bridge between
user actions and formal transformation rule application.

Each of Dau's six rules has a distinct interaction pattern:

    DC+  Subject + spot: select elements to enclose, or a spot (area) for an
                      empty double cut around nothing (both optional).
    DC-  Single-step: select the outer cut of a double-cut pair.
    ERA  Single-step: select a closed subgraph in a positive area.
    INS  Two-step:    (a) provide content to insert (EGIF or subgraph),
                      (b) select a negative target area.
    IT+  Two-step:    (a) select source subgraph,
                      (b) select destination area (more deeply nested).
    IT-  Single-step: select candidate copy (engine verifies isomorphism
                      with original in enclosing area).

This module provides a ``RuleInteraction`` for each rule that:
- Declares the required interaction steps
- Validates user input at each step
- Builds a valid ``TransformationContext`` when all steps are complete
- Applies the rule and returns the result

No GUI dependency — this is pure logic.

### Classes

#### `ApplyResult`

Result of applying a rule through the interaction protocol.

**Methods**:

- `__init__(self, success: bool, result_egi: Optional[egi_core_dau.RelationalGraphWithCuts] = None, rule_name: str = '', message: str = '', changes_made: Dict[str, Any] = <factory>, transformation_result: Optional[formal_transformation_rules.TransformationResult] = None, context: Optional[formal_transformation_rules.TransformationContext] = None) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `DCMinusInteraction`

DC- (Double Cut Erasure): select the outer cut of a double-cut pair.

**Methods**:

- `apply(self, state: rule_interaction.InteractionState) -> rule_interaction.ApplyResult`
  Validate all steps, build context, apply rule.
- `build_context(self, state)`
  Build a TransformationContext from completed steps.
- `steps(self) -> List[rule_interaction.InteractionStep]`
  Declare the interaction steps this rule requires.
- `validate_step(self, step, user_input, state)`
  Validate user input for one step. Returns StepResult.

#### `DCPlusInteraction`

DC+ (Double Cut Insertion): enclose a subject, or a spot around nothing.

Two optional steps, following the Spot/Subject grammar:

- ``select`` (the Subject): the elements to enclose.  When non-empty, the
  double cut wraps exactly those elements (in their common area).
- ``select_area`` (the Spot): the area to place the double cut in.  When
  the Subject is empty but a Spot is given, an *empty* double cut is
  inserted there — a double negative around nothing, even in a non-empty
  area (``enclose_empty``).

With neither step provided, DC+ falls back to the convenience default:
enclose every element currently on the sheet (the author's ruling R4:
kept, and the recorded step names what it enclosed — see
``dc_plus_default_enclosure``).

A Subject and a Spot together must agree: Dau Def 15.2 (p.162) inserts the
double cut in the context whose contents it encloses, so a Spot that is
not the Subject's own area names no move and is refused. Until 2026-11-27
the Spot was ignored and the double cut went in the Subject's area.

**Methods**:

- `apply(self, state: rule_interaction.InteractionState) -> rule_interaction.ApplyResult`
  Validate all steps, build context, apply rule.
- `build_context(self, state)`
  Build a TransformationContext from completed steps.
- `steps(self) -> List[rule_interaction.InteractionStep]`
  Declare the interaction steps this rule requires.
- `validate_step(self, step, user_input, state)`
  Validate user input for one step. Returns StepResult.

#### `ERAInteraction`

ERA (Erasure): select a closed subgraph in a positive area.

**Methods**:

- `apply(self, state: rule_interaction.InteractionState) -> rule_interaction.ApplyResult`
  Validate all steps, build context, apply rule.
- `build_context(self, state)`
  Build a TransformationContext from completed steps.
- `steps(self) -> List[rule_interaction.InteractionStep]`
  Declare the interaction steps this rule requires.
- `validate_step(self, step, user_input, state)`
  Validate user input for one step. Returns StepResult.

#### `INSInteraction`

INS (Insertion): provide content + select a negative target area.

Content is provided as EGIF text.  The engine parses it, assigns fresh
IDs to avoid collisions, and merges the parsed graph's sheet-level
elements into the target area.

**Methods**:

- `apply(self, state)`
  Override apply to use the unified INS implementation.
- `build_context(self, state)`
  Build a TransformationContext from completed steps.
- `steps(self) -> List[rule_interaction.InteractionStep]`
  Declare the interaction steps this rule requires.
- `validate_step(self, step, user_input, state)`
  Validate user input for one step. Returns StepResult.

#### `ITMinusInteraction`

IT- (Deiteration): select candidate copy; engine verifies isomorphism.

The original is looked for in the candidate's own area and in every area
enclosing it (Dau Def 15.2, p.162, 164: iteration copies into any context
c <= ctx(G0), c = ctx(G0) included, so a copy may stand beside its
original), and it shares no element with the candidate. Until 2026-11-27
only strictly enclosing areas were searched.

The candidate is taken as named (the author's ruling R3): an edge goes
without its vertices, and a vertex named without all its edges is refused
with its closure offered, as ERA refuses it. Until 2026-11-27 the closure
was deiterated in its place — a larger erasure than the one named.

The candidate is what one iteration inserts (R13, 2026-11-28): a copy on
the very line of its original, in the original's own area, is refused and
the refusal names the derived rule that performs it; a copy with the
identity edges iteration added is deiterated with them. What counts as an
original is ``DeiterationRule.find_originals``' to say, here and at apply.

Since R21 (2026-11-29) a copy hooked to a line standing further out than
its original's area is refused the same way: no subgraph holds an edge
whose vertex it does not hold (Def 12.10, p.132), and the derived rule
adds a vertex to the ligature first (Def 12.14, p.137).

**Methods**:

- `apply(self, state: rule_interaction.InteractionState) -> rule_interaction.ApplyResult`
  Validate all steps, build context, apply rule.
- `build_context(self, state)`
  Build a TransformationContext from completed steps.
- `steps(self) -> List[rule_interaction.InteractionStep]`
  Declare the interaction steps this rule requires.
- `validate_step(self, step, user_input, state)`
  Validate user input for one step. Returns StepResult.

#### `ITPlusInteraction`

IT+ (Iteration): copy subgraph to a more deeply nested area.

**Methods**:

- `apply(self, state: rule_interaction.InteractionState) -> rule_interaction.ApplyResult`
  Validate all steps, build context, apply rule.
- `build_context(self, state)`
  Build a TransformationContext from completed steps.
- `steps(self) -> List[rule_interaction.InteractionStep]`
  Declare the interaction steps this rule requires.
- `validate_step(self, step, user_input, state)`
  Validate user input for one step. Returns StepResult.

#### `InteractionState`

Tracks progress through a multi-step interaction.

**Methods**:

- `__init__(self, rule_name: str, egi: egi_core_dau.RelationalGraphWithCuts, completed_steps: Dict[str, rule_interaction.StepResult] = <factory>, is_complete: bool = False, error: Optional[str] = None) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `InteractionStep`

One step in a rule's interaction workflow.

**Methods**:

- `__init__(self, step_id: str, kind: rule_interaction.StepKind, prompt: str, optional: bool = False) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `RuleInteraction`

Base class for rule-specific interaction workflows.

Subclasses override ``steps``, ``validate_step``, and ``build_context``.
The ``apply`` method is final — it validates all steps, builds the context,
checks preconditions, and applies the rule.

**Methods**:

- `apply(self, state: rule_interaction.InteractionState) -> rule_interaction.ApplyResult`
  Validate all steps, build context, apply rule.
- `build_context(self, state: rule_interaction.InteractionState) -> formal_transformation_rules.TransformationContext`
  Build a TransformationContext from completed steps.
- `steps(self) -> List[rule_interaction.InteractionStep]`
  Declare the interaction steps this rule requires.
- `validate_step(self, step: rule_interaction.InteractionStep, user_input: Any, state: rule_interaction.InteractionState) -> rule_interaction.StepResult`
  Validate user input for one step. Returns StepResult.

#### `StepKind`

Kind of user input a step requires.

#### `StepResult`

Validated result of one interaction step.

**Methods**:

- `__init__(self, step_id: str, valid: bool, data: Any = None, message: str = '', expanded_selection: Optional[FrozenSet[str]] = None, proposed_selection: Optional[FrozenSet[str]] = None) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

### Functions

#### `advance_interaction(state: rule_interaction.InteractionState, user_input: Any) -> rule_interaction.StepResult`

Advance an interaction by providing input for the next incomplete step.

Finds the first step not yet in ``state.completed_steps`` and validates
``user_input`` against it.

#### `apply_interaction(state: rule_interaction.InteractionState) -> rule_interaction.ApplyResult`

Apply the rule after all interaction steps are complete.

#### `begin_interaction(rule_name: str, egi: egi_core_dau.RelationalGraphWithCuts) -> rule_interaction.InteractionState`

Start a new interaction session for a rule.

#### `dc_plus_default_enclosure(egi: egi_core_dau.RelationalGraphWithCuts, selection, target) -> Optional[List[str]]`

What a DC+ given neither subject nor spot encloses: everything on the
sheet. ``None`` when either was given, since the move then names its own
subject or spot. A recorder adds this to the step it records, so that the
one move nobody named is recorded with what it did (the author's ruling
R4, 2026-11-25).

#### `get_interaction(rule_name: str) -> rule_interaction.RuleInteraction`

Get the interaction workflow for a rule by name.

#### `insert_from_egif(host_egi: egi_core_dau.RelationalGraphWithCuts, target_area: str, egif_text: str) -> formal_transformation_rules.TransformationResult`

Parse EGIF and merge its sheet-level elements into target_area.

This is the canonical insertion implementation, used by both the
interaction protocol (INSInteraction) and the Endoporeutic Game engine.

Fresh UUIDs are assigned to all inserted elements to avoid ID collisions.
Nested cuts and their contents are copied recursively.

Args:
    host_egi: The graph to insert into.
    target_area: The area (must be negative) to receive the new elements.
    egif_text: EGIF string describing the content to insert.

Returns:
    TransformationResult with the updated EGI on success.

---

## single_object_ligature_detector.py

**Path**: `src/single_object_ligature_detector.py`  
**Status**: Protected Core Module

### Module Description

Definition 16.8: Single-Object Ligature Detection
Implements Dau's formal definition for identifying ligatures that represent single objects.

### Classes

#### `LigatureAnalysis`

Analysis result for a ligature structure.

**Methods**:

- `__init__(self, vertices: Set[str], identity_edges: Set[str], is_single_object: bool, violation_reasons: List[str], context_mapping: Dict[str, str], cycles: List[List[str]]) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `SingleObjectLigatureDetector`

Implements Dau's Definition 16.8 for detecting single-object ligatures.

A ligature (W,F) is single-object iff:
1. No identity-link f in F with w1 f w2 where f < w1 and f < w2
2. No vertices w1, w2, w in W and f1, f2 in F with w1 != w2, w1 f1 w f2 w2,
   where w < w1 and w < w2
3. No vertices w1, w2 in W in a cycle where w2 < w1

**Methods**:

- `__init__(self, egi: Optional[egi_core_dau.RelationalGraphWithCuts] = None)`
  Initialize detector with optional EGI.
- `is_single_object_ligature(self, ligature_vertices: List[str]) -> Tuple[bool, List[str]]`
  Check if ligature represents a single object.
- `separate_into_single_object_components(self, ligature_vertices: List[str]) -> List[List[str]]`
  Separate ligature into single-object components.

### Functions

#### `demonstrate_single_object_ligature_detection()`

Demonstrate single-object ligature detection.

---

## subgraph_closure_validator.py

**Path**: `src/subgraph_closure_validator.py`  
**Status**: Protected Core Module

### Module Description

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

### Classes

#### `ClosureAnalysis`

Result of analyzing subgraph closure.

**Methods**:

- `__init__(self, is_closed: bool, original_selection: FrozenSet[str], closed_subgraph: FrozenSet[str], violations: List[subgraph_closure_validator.ClosureViolation], added_elements: Set[str], enlargement: FrozenSet[str] = frozenset()) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).
- `get_summary(self) -> str`
  Get human-readable summary of closure analysis.

#### `ClosureViolation`

Describes why a subgraph is not closed.

**Methods**:

- `__init__(self, element_id: str, violation_type: str, missing_elements: Set[str], description: str) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).

#### `SubgraphClosureValidator`

Validates and expands subgraphs to ensure closure per Dau's requirements.

A closed subgraph must satisfy:
1. All edges in subgraph connect only to vertices in subgraph
   (Beta: vertices in ancestor areas of context_area are free)
2. All vertices in subgraph that have edges in the SAME area
   must have those edges in subgraph
3. All cuts in subgraph must have their full contents in subgraph
4. Ligatures connecting vertices must be fully contained

**Methods**:

- `__init__(self, egi: egi_core_dau.RelationalGraphWithCuts)`
  Initialize self.  See help(type(self)) for accurate signature.
- `analyze_closure(self, selection: FrozenSet[str], allow_expansion: bool = True, context_area: Optional[str] = None, for_erasure: bool = False, edges_alone: bool = False) -> subgraph_closure_validator.ClosureAnalysis`
  Analyze if selection forms a closed subgraph.
- `describe_enlargement(self, analysis: subgraph_closure_validator.ClosureAnalysis, verb: str = 'erase') -> str`
  The refusal a rule gives a selection whose closure is larger than
- `get_expansion_description(self, analysis: subgraph_closure_validator.ClosureAnalysis) -> str`
  Get detailed description of what was added to achieve closure.
- `named_by(self, selection) -> Set[str]`
  ``selection`` with the whole contents of every cut in it — what the
- `proposed_selection(self, analysis: subgraph_closure_validator.ClosureAnalysis) -> Optional[FrozenSet[str]]`
  The closure of an enlarged selection, in the form a caller can name
- `validate_for_transformation(self, selection: FrozenSet[str], rule_name: str, context_area: Optional[str] = None) -> Tuple[bool, str, FrozenSet[str]]`
  Validate selection for INS/ERA transformation.

### Functions

#### `create_validator(egi: egi_core_dau.RelationalGraphWithCuts) -> subgraph_closure_validator.SubgraphClosureValidator`

Factory function to create a closure validator.

#### `top_elements(egi: egi_core_dau.RelationalGraphWithCuts, selection) -> FrozenSet[str]`

``selection`` without what its own cuts already bring.

A subgraph that contains a cut contains the cut's whole area (Dau
Def 12.10, p.132), so a cut named together with some of its contents names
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

---

## universe_of_discourse.py

**Path**: `src/universe_of_discourse.py`  
**Status**: Protected Core Module

### Module Description

Universe of Discourse - The Fundamental Entity

The Universe of Discourse (UoD) is the complete diachronic process of logical
reasoning. It captures both synchronic states (EGI snapshots) and diachronic
evolution (transformation history).

Key Insight:
- UoD = The entire film (diachronic process)
- EGI = A single frame (synchronic snapshot)
- Full meaning emerges from the sequence, not individual frames

Philosophical Foundation:
- Aligns with Peirce's pragmatism (meaning from transformations)
- Honors dialogical inquiry (justification through Endoporeutic Game)
- Captures fallibilism (knowledge evolves through inquiry)

See: UNIVERSE_OF_DISCOURSE_ARCHITECTURE.md for complete philosophy

### Classes

#### `EntityCategory`

Category/provenance of Universe of Discourse.

Distinguishes between static imports (literature examples) and dynamic
reasoning sessions (user inquiry, proofs, games).

#### `EntityMetadata`

Metadata for a Universe of Discourse.

Captures identity, provenance, authorship, and temporal information
for both static and dynamic UoDs.

**Methods**:

- `__init__(self, uod_id: str, uod_type: universe_of_discourse.UoDType, name: str, description: str, category: universe_of_discourse.UoDCategory, created: datetime.datetime, last_modified: datetime.datetime, current_state_id: Optional[str] = None, total_states: int = 1, total_transformations: int = 0, authors: List[str] = <factory>, tags: Set[str] = <factory>, corpus_path: Optional[pathlib.Path] = None, source_citation: Optional[str] = None, related_uods: List[str] = <factory>, domain_contexts: Set[str] = <factory>, natural_language_summary: Optional[str] = None, style_name: str = 'dau-compliant@1.0') -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).
- `from_dict(data: dict) -> 'UoDMetadata'`
  Deserialize from dictionary.
- `to_dict(self) -> dict`
  Serialize to dictionary.

#### `EntityType`

Type of Universe of Discourse.

Distinguishes between static (single state) and dynamic (full history) UoDs.

#### `GraphEntity`

The fundamental entity: a diachronic process of logical reasoning.

A Universe of Discourse (UoD) is NOT a static EGI diagram, but the complete
evolving environment in which EGIs exist, make sense, and undergo justified
transformations.

Components:
1. Transformation History (the log): Recorded sequence of justified rule applications
2. Synchronic States (the frames): (EGI, LayoutDeltas) at each point in time
3. In-forming Events (the driver): User actions that drive evolution

Metaphor: 
- UoD = The entire film (diachronic process)
- EGI = A single frame or photograph (synchronic snapshot)
- Full meaning emerges from watching the sequence unfold

Can represent:
1. Static UoD: Single EGI state, no history (literature imports)
2. Dynamic UoD: Complete transformation history (active reasoning)

Usage Across Modules:
- Organon (Archive): Browse history, explore states, export proofs
- Ergasterion (Workshop): Practice transformations (ephemeral, no main UoD)
- Agon (Arena): Validate changes, record history, Endoporeutic Game

See: UNIVERSE_OF_DISCOURSE_ARCHITECTURE.md for complete philosophy

**Methods**:

- `__init__(self, metadata: universe_of_discourse.UoDMetadata, current_egi: egi_core_dau.RelationalGraphWithCuts, current_layout_deltas: Optional[Dict[str, Any]] = None, history: Optional[egi_transformation_history.EGITransformationHistory] = None, _current_egif: Optional[str] = None, _current_cgif: Optional[str] = None, _current_clif: Optional[str] = None) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).
- `get_current_cgif(self) -> Optional[str]`
  Get CGIF (Conceptual Graph Interchange Format) for current state.
- `get_current_clif(self) -> Optional[str]`
  Get CLIF (Common Logic Interchange Format) for current state.
- `get_current_egif(self) -> str`
  Get EGIF (Existential Graph Interchange Format) for current state.
- `get_current_state(self) -> egi_transformation_history.StateSnapshot`
  Get the current state snapshot.
- `get_state(self, state_id: str) -> egi_transformation_history.StateSnapshot`
  Get a specific historical state by ID.
- `get_state_range(self, from_state_id: str, to_state_id: str) -> List[egi_transformation_history.StateSnapshot]`
  Get sequence of states between two points in history.
- `get_transformation(self, step_id: str) -> egi_transformation_history.TransformationStep`
  Get a specific transformation step by ID.
- `promote_to_historical(self, initial_description: str = 'Initial state')`
  Promote standalone UoD to historical by creating initial snapshot.
- `update_current_state(self, new_egi: egi_core_dau.RelationalGraphWithCuts, new_layout_deltas: Optional[Dict[str, Any]] = None)`
  Update current state (invalidates caches).

#### `UniverseOfDiscourse`

The fundamental entity: a diachronic process of logical reasoning.

A Universe of Discourse (UoD) is NOT a static EGI diagram, but the complete
evolving environment in which EGIs exist, make sense, and undergo justified
transformations.

Components:
1. Transformation History (the log): Recorded sequence of justified rule applications
2. Synchronic States (the frames): (EGI, LayoutDeltas) at each point in time
3. In-forming Events (the driver): User actions that drive evolution

Metaphor: 
- UoD = The entire film (diachronic process)
- EGI = A single frame or photograph (synchronic snapshot)
- Full meaning emerges from watching the sequence unfold

Can represent:
1. Static UoD: Single EGI state, no history (literature imports)
2. Dynamic UoD: Complete transformation history (active reasoning)

Usage Across Modules:
- Organon (Archive): Browse history, explore states, export proofs
- Ergasterion (Workshop): Practice transformations (ephemeral, no main UoD)
- Agon (Arena): Validate changes, record history, Endoporeutic Game

See: UNIVERSE_OF_DISCOURSE_ARCHITECTURE.md for complete philosophy

**Methods**:

- `__init__(self, metadata: universe_of_discourse.UoDMetadata, current_egi: egi_core_dau.RelationalGraphWithCuts, current_layout_deltas: Optional[Dict[str, Any]] = None, history: Optional[egi_transformation_history.EGITransformationHistory] = None, _current_egif: Optional[str] = None, _current_cgif: Optional[str] = None, _current_clif: Optional[str] = None) -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).
- `get_current_cgif(self) -> Optional[str]`
  Get CGIF (Conceptual Graph Interchange Format) for current state.
- `get_current_clif(self) -> Optional[str]`
  Get CLIF (Common Logic Interchange Format) for current state.
- `get_current_egif(self) -> str`
  Get EGIF (Existential Graph Interchange Format) for current state.
- `get_current_state(self) -> egi_transformation_history.StateSnapshot`
  Get the current state snapshot.
- `get_state(self, state_id: str) -> egi_transformation_history.StateSnapshot`
  Get a specific historical state by ID.
- `get_state_range(self, from_state_id: str, to_state_id: str) -> List[egi_transformation_history.StateSnapshot]`
  Get sequence of states between two points in history.
- `get_transformation(self, step_id: str) -> egi_transformation_history.TransformationStep`
  Get a specific transformation step by ID.
- `promote_to_historical(self, initial_description: str = 'Initial state')`
  Promote standalone UoD to historical by creating initial snapshot.
- `update_current_state(self, new_egi: egi_core_dau.RelationalGraphWithCuts, new_layout_deltas: Optional[Dict[str, Any]] = None)`
  Update current state (invalidates caches).

#### `UoDCategory`

Category/provenance of Universe of Discourse.

Distinguishes between static imports (literature examples) and dynamic
reasoning sessions (user inquiry, proofs, games).

#### `UoDMetadata`

Metadata for a Universe of Discourse.

Captures identity, provenance, authorship, and temporal information
for both static and dynamic UoDs.

**Methods**:

- `__init__(self, uod_id: str, uod_type: universe_of_discourse.UoDType, name: str, description: str, category: universe_of_discourse.UoDCategory, created: datetime.datetime, last_modified: datetime.datetime, current_state_id: Optional[str] = None, total_states: int = 1, total_transformations: int = 0, authors: List[str] = <factory>, tags: Set[str] = <factory>, corpus_path: Optional[pathlib.Path] = None, source_citation: Optional[str] = None, related_uods: List[str] = <factory>, domain_contexts: Set[str] = <factory>, natural_language_summary: Optional[str] = None, style_name: str = 'dau-compliant@1.0') -> None`
  Initialize self.  See help(type(self)) for accurate signature.
- `__repr__(self)`
  Return repr(self).
- `from_dict(data: dict) -> 'UoDMetadata'`
  Deserialize from dictionary.
- `to_dict(self) -> dict`
  Serialize to dictionary.

#### `UoDType`

Type of Universe of Discourse.

Distinguishes between static (single state) and dynamic (full history) UoDs.

---

## Usage Notes

### Import Patterns
```python
# Recommended import style
from module_name import function_name
from module_name import ClassName

# Not: from src.module_name import ...
```

### Immutability
The EGI model is immutable. Use `.with_*()` methods:

```python
# Correct
new_egi = egi.with_vertex(vertex)

# Incorrect
egi.add_vertex(vertex)  # No such method
```

### Error Handling
Check return values and handle ``None`` cases:

```python
result = transform_egi(egi, rule)
if result is None:
    # Handle transformation failure
    pass
```

---

*For usage examples, see [CORE_API_USAGE_GUIDE.md](CORE_API_USAGE_GUIDE.md).*


:::
