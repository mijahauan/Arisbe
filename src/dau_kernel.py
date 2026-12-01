"""The kernel: Dau's rules as an independent judge of single steps.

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
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from itertools import combinations
from typing import Dict, List, Optional, Tuple

from frozendict import frozendict

from egi_core_dau import Cut as CutEl
from egi_core_dau import Edge, RelationalGraphWithCuts, Vertex
from egif_parser_dau import parse_egif
from graph_isomorphism_engine import GraphIsomorphismEngine

G = RelationalGraphWithCuts


# -- area helpers -------------------------------------------------------------

def all_areas(g: G) -> List[str]:
    return [g.sheet] + sorted(c.id for c in g.Cut)


def ancestors(g: G, area: str) -> List[str]:
    """``area`` and every context enclosing it, innermost first, ending at the sheet."""
    out = [area]
    while area != g.sheet:
        area = g.get_context(area)
        out.append(area)
    return out


def edges_on(g: G, vid: str) -> List[str]:
    return sorted(e for e, seq in g.nu.items() if vid in seq)


def dominating_nodes(g: G) -> bool:
    """Dau Def 12.5: ctx(e) <= ctx(v) — each vertex's context is the edge's or encloses it.

    A copy, not a move: ``tests/tarski.py`` keeps its own, because the semantic
    evaluator that checks the kernel's results must not borrow from the kernel."""
    for e, seq in g.nu.items():
        chain = ancestors(g, g.get_context(e))
        if any(g.get_context(v) not in chain for v in seq):
            return False
    return True


# -- Dau's rules --------------------------------------------------------------

@dataclass(frozen=True)
class Rule:
    name: str
    cite: str
    direction: str          # "one-way" | "equivalence"
    judged: bool            # does legal() judge this rule's moves?


RULE_TABLE: Tuple[Rule, ...] = (
    Rule("ERA", "Def 15.2 erasure, p.162-163: positive contexts", "one-way", True),
    # INS is the insertion of standalone content — a closed subgraph (an isolated
    # vertex included) — which is what the protocol's INS performs. Inserting an
    # edge onto vertices already present (p.163: erasing an edge keeps its
    # vertices, V^(e) := V, and insertion is its inverse) is INS_EDGE, below.
    Rule("INS", "Def 15.2 insertion of a closed subgraph, p.162-163: negative contexts", "one-way", True),
    Rule("INS_EDGE", "Def 15.2 insertion of an edge onto existing vertices, p.163: negative contexts", "one-way", True),
    Rule("IT+", "Def 15.2 iteration, p.162, 164: no polarity condition", "equivalence", True),
    # The second clause of the iteration rule (p.162), a rule in its own right
    # by the author's ruling of 2026-11-25 (R2, option A): the only place the
    # text links a vertex above a cut to one inside it.
    Rule("ITERATE_VERTEX", "Def 15.2 iteration, second clause, p.162: a new vertex w and an "
         "identity edge between v and w, into a cut c <= ctx(v)", "equivalence", True),
    Rule("IT-", "Def 15.2 deiteration, p.162, 164", "equivalence", True),
    Rule("DC+", "Def 15.2 double cuts, p.162, 164: any context", "equivalence", True),
    Rule("DC-", "Def 15.2 double cuts, p.162, 164: any context", "equivalence", True),
    Rule("VERTEX_INS", "Def 15.2 inserting a vertex, p.162, 163: any context", "equivalence", True),
    Rule("VERTEX_ERA", "Def 15.2 erasing a vertex, p.162, 163: any context", "equivalence", True),
    Rule("MOVE_BRANCHES", "Lemma 16.1, p.167", "equivalence", True),
    Rule("EXTEND_LIGATURE", "Lemma 16.2, p.170", "equivalence", True),
    Rule("RETRACT_LIGATURE", "Lemma 16.3, p.171", "equivalence", True),
    Rule("REARRANGE_LIGATURE", "Def 16.4, Cor 16.5, p.172-173", "equivalence", True),
    Rule("SPLIT_VERTEX", "Def 16.6, Lemma 16.7, p.173-176", "equivalence", True),
    Rule("MERGE_VERTICES", "Def 16.6 merging, p.174", "equivalence", True),
    # One of Dau's three transformation rules for ligatures, and a step of the
    # calculus like any other (p.165). Judged and built since 2026-11-29, when
    # the author ruled that iteration's link be held to the 2008 text (R20):
    # the split scribes its edge the other way, so a joined copy is split,
    # TURNED, and only then deiterated.
    Rule("ORIENT_IDENTITY", "Def 12.14 changing the orientation of an identity-edge, p.137",
         "equivalence", True),
    Rule("LIGATURE_VERTEX", "Def 12.14 adding/removing a vertex, p.137", "equivalence", False),
    Rule("CONSTANT_IDENTITY", "Def 24.10 constant identity rule, p.269", "equivalence", True),
    Rule("CONSTANT_EXISTENCE", "Def 24.10 existence of constants, p.269", "equivalence", True),
    Rule("SEPARATE_CONSTANT", "Def 24.6, Def 24.10, p.263-269", "equivalence", False),
)
RULES = {r.name: r for r in RULE_TABLE}


@dataclass(frozen=True)
class Move:
    rule: str
    selection: Tuple[str, ...] = ()
    target: Optional[str] = None
    content: Optional[str] = None
    hooks: Tuple[Tuple[str, int], ...] = ()   # SPLIT_VERTEX: (edge id, 0-based position)
    # IT+: (v, w) — the copy of v is linked to w, a vertex already in the target
    # context with wΘv (Def 15.2, p.164: the sets W_v and the fresh edges F).
    links: Tuple[Tuple[str, str], ...] = ()


def elements(g: G) -> List[str]:
    return sorted([v.id for v in g.V] + [e.id for e in g.E] + [c.id for c in g.Cut])


def same_graph(g: G, h: G) -> bool:
    """Whether two EGIs are one graph up to the names of their elements — full
    isomorphism over every vertex, edge and cut. Settled by the names the two
    share where that can be done (``_same_keeping_names``), and otherwise by
    the search (``_isomorphic_by_search``)."""
    return _same_keeping_names(g, h) or _isomorphic_by_search(g, h)


def _isomorphic_by_search(g: G, h: G) -> bool:
    """The same question, put to the same engine, as
    ``eg_navigation.same_graph``; asked here without importing that module
    (see the note at the top)."""
    return GraphIsomorphismEngine().test_cross_egi_isomorphism(
        g, frozenset(elements(g)), h, frozenset(elements(h))).is_isomorphic


def _carried_onto(g: G, h: G, phi: Dict[str, str]) -> bool:
    """Whether the map ``phi`` of names carries ``g`` onto ``h``: the sheet to
    the sheet, each vertex to a vertex of the same constant and sort, each edge
    to an edge of the same relation on the images of its vertices in order,
    each cut to a cut, each area to the images of what it holds, a quotation
    to a quotation. That is what an isomorphism of EGIs is; here it is read
    off one given map, and nothing is searched."""
    p = phi.__getitem__
    try:
        return (
            p(g.sheet) == h.sheet
            and {(p(v.id), v.label, v.is_generic) for v in g.V}
            == {(v.id, v.label, v.is_generic) for v in h.V}
            and {p(e.id) for e in g.E} == {e.id for e in h.E}
            and {p(c.id) for c in g.Cut} == {c.id for c in h.Cut}
            and {p(e): (g.rel[e], tuple(p(x) for x in g.nu[e])) for e in g.nu}
            == {e: (h.rel[e], tuple(h.nu[e])) for e in h.nu}
            and {p(a): frozenset(p(x) for x in xs) for a, xs in g.area.items() if xs}
            == {a: frozenset(xs) for a, xs in h.area.items() if xs}
            and {p(v): s for v, s in g.sort.items()} == dict(h.sort)
            and {p(c): p(v) for c, v in g.quotation.items()} == dict(h.quotation)
        )
    except KeyError:
        return False


# How many pairings of fresh elements are read before the search is asked.
PAIRINGS_READ = 720


def _fresh_classes(g: G, h: G, fresh_g: set, fresh_h: set):
    """The elements only one graph names, sorted into classes that a map
    keeping the shared names must respect: by what an element is, and by how
    it stands to elements with kept names and to the classes of the others,
    refined until the classes stop dividing. Proposes pairings and proves
    nothing — a wrong class costs a proof that would have been found, never a
    false one, because every pairing is read by ``_carried_onto``."""
    def setting(x, fresh):
        vertex = {v.id: v for v in x.V}
        within = {el: a for a, xs in x.area.items() for el in xs}
        hooks: Dict[str, list] = {}
        for e, vs in x.nu.items():
            for i, v in enumerate(vs):
                hooks.setdefault(v, []).append((e, i))
        colour = {}
        for el in fresh:
            if el in vertex:
                colour[el] = ("v", vertex[el].label, vertex[el].is_generic, x.sort.get(el, ""))
            elif el in x.nu:
                colour[el] = ("e", x.rel[el], len(x.nu[el]))
            else:
                colour[el] = ("c", el == x.sheet, el in x.quotation)
        return fresh, within, hooks, colour

    def refined(x, fresh, within, hooks, colour):
        def name(el):
            return colour[el] if el in fresh else ("kept", el)
        return {el: repr((colour[el], name(within.get(el)),
                          tuple(name(v) for v in x.nu.get(el, ())),
                          sorted(repr((name(e), i)) for e, i in hooks.get(el, ())),
                          sorted(repr(name(c)) for c in x.area.get(el, ()))))
                for el in fresh}

    sides = [(g,) + setting(g, fresh_g), (h,) + setting(h, fresh_h)]
    classes = 0
    for _round in range(len(fresh_g) + 2):
        raw = [refined(*side) for side in sides]
        rank = {c: k for k, c in enumerate(sorted(set(raw[0].values()) | set(raw[1].values())))}
        for side, colours in zip(sides, raw):
            side[-1].clear()
            side[-1].update({el: rank[c] for el, c in colours.items()})
        if len(rank) == classes:
            break
        classes = len(rank)
    grouped = []
    for k in range(classes):
        grouped.append((sorted(el for el, c in sides[0][-1].items() if c == k),
                        sorted(el for el, c in sides[1][-1].items() if c == k)))
    return grouped


def _same_keeping_names(g: G, h: G) -> bool:
    """Whether some map that keeps every name ``g`` and ``h`` share carries
    ``g`` onto ``h``. A rule changes little, and a result built from a graph
    keeps the names of what it does not touch, so the names nearly always say
    which element is which; the elements only one side names are paired off
    class by class (``_fresh_classes``), every way, while those ways are few
    (``PAIRINGS_READ``).

    True is a proof — an isomorphism in hand, checked by ``_carried_onto``.
    False says only that no such map was found: two graphs with no name in
    common may still be one graph, which is the search's to say."""
    names_g, names_h = set(elements(g)) | {g.sheet}, set(elements(h)) | {h.sheet}
    fresh_g, fresh_h = names_g - names_h, names_h - names_g
    if len(fresh_g) != len(fresh_h):
        return False
    classes = _fresh_classes(g, h, fresh_g, fresh_h) if fresh_g else []
    pairings = 1
    for only_g, only_h in classes:
        if len(only_g) != len(only_h):
            return False
        for k in range(2, len(only_g) + 1):
            pairings *= k
        if pairings > PAIRINGS_READ:
            return False
    kept = {name: name for name in names_g & names_h}
    for choice in itertools.product(*(itertools.permutations(only_h) for _g, only_h in classes)):
        phi = dict(kept)
        for (only_g, _h), images in zip(classes, choice):
            phi.update(zip(only_g, images))
        if _carried_onto(g, h, phi):
            return True
    return False


# -- legal -------------------------------------------------------------------

Verdict = Tuple[Optional[bool], str]
IT_MINUS_BUDGET = 20000


def expand(g: G, ids) -> set:
    """``ids`` with the whole contents of every cut among them."""
    out, stack = set(), list(ids)
    while stack:
        x = stack.pop()
        if x not in out:
            out.add(x)
            stack.extend(g.area.get(x, ()))
    return out


def tops(g: G, X: set) -> List[str]:
    return sorted(x for x in X if g.get_context(x) not in X)


def positive(g: G, area: str) -> bool:
    """The sheet is positive; an outermost cut's area is negative (the reading
    the calculus requires — Def 12.4's printed count includes the cut itself)."""
    return (len(ancestors(g, area)) - 1) % 2 == 0


def _one_context(g: G, X: set) -> Optional[str]:
    ctxs = {g.get_context(t) for t in tops(g, X)}
    return next(iter(ctxs)) if len(ctxs) == 1 else None


def _nothing_dangles(g: G, X: set) -> bool:
    vids = {v.id for v in g.V}
    return all(set(edges_on(g, x)) <= X for x in X if x in vids)


def _touches_quotation(g: G, ids, target) -> bool:
    """Whether the *whole* selection — not just the ids named — reaches the
    quotation apparatus or an oval's interior. A cut in ``ids`` carries
    everything under it into the check (Def 15.2's rules act on a selection
    plus its contents, e.g. ERA of a closed subgraph), so a plain cut that
    merely CONTAINS an oval must be caught too, not only the oval cut itself."""
    if not g.quotation and not g.sort:
        return False
    apparatus = set(g.quotation) | set(g.quotation.values()) | set(g.sort)
    inside = set().union(*(expand(g, [c]) for c in g.quotation)) if g.quotation else set()
    X = expand(g, ids)
    return bool(X & (apparatus | inside)) or target in inside


def legal(g: G, m: Move) -> Verdict:
    rule = RULES[m.rule]
    if not rule.judged:
        return None, f"not judged: {m.rule}'s parameters underdetermine the move"
    if not dominating_nodes(g):
        return None, "not judged: the source is not an EGI (Def 12.5)"
    known = set(elements(g))
    if any(x not in known for x in m.selection):
        return False, "the selection names an unknown element"
    if m.target is not None and m.target not in all_areas(g):
        return False, "the target is not a context"
    if m.rule in ("IT+", "IT-", "ITERATE_VERTEX") and (g.quotation or g.sort):
        # Iteration/deiteration compare structure across two contexts (Def
        # 15.2, p.162, 164); a quotation-bearing graph makes that comparison
        # cross the B-min opacity boundary (Arisbe's, not Dau's) no matter
        # which elements are selected, so the whole rule is left unjudged
        # rather than checked selection-by-selection.
        return None, "not judged: IT± on a quotation-bearing graph (B-min opacity)"
    if _touches_quotation(g, m.selection, m.target):
        return None, "not judged: the quotation apparatus (B-min is Arisbe's, not Dau's)"
    return _LEGAL[m.rule](g, m)


def _era(g: G, m: Move) -> Verdict:
    """Def 15.2 erasure (p.162-163): in a positive context, any directly
    enclosed edge, isolated vertex, or closed subgraph may be erased.

    Shared-vertex reading: an edge may go without its vertex — Dau's edge
    rule carries no closure condition (p.163) — and a selection holding an
    edge on an outer line is Dau's own worked derivation (add a vertex to the
    ligature, erase, erase; p.164-165). A multi-element selection is a run of
    erasures in one context, so it must sit in one positive context and leave
    no edge without its vertex."""
    if not m.selection:
        return False, "empty selection"
    X = expand(g, m.selection)
    c = _one_context(g, X)
    if c is None:
        return False, "the selection spans several contexts"
    if not positive(g, c):
        return False, "the context is negative"
    if not _nothing_dangles(g, X):
        return False, "a selected vertex would leave an edge behind"
    return True, "positive context, nothing left dangling"


def _ins(g: G, m: Move) -> Verdict:
    """Def 15.2 insertion (p.162-163): in a negative context, any edge,
    isolated vertex, or closed subgraph may be inserted. The content is a
    standalone graph, so it is closed and has dominating nodes.

    The result must still be an EGI over one alphabet: a relation name has ONE
    arity ar(R) (Def 12.6, p.124) and every edge carries it, |e| = ar(κ(e))
    (Def 12.7, p.124). So the content may not use a name at an arity the host's
    own edges already give it (Task 10: tier B's dau_2006_p112_ligature,
    ``*x (P x) ~[ (Q x) (R x) ]``, uses R unary).

    This consulted ``g.alphabet`` first and fell back to the edges. Since
    2026-09-24 the alphabet is derived from those same edges, so the two
    branches read one fact twice; the edges are kept because they are the fact,
    and legal() is left owing the core nothing but the ink."""
    try:
        h = parse_egif(m.content or "")
    except Exception:
        return False, "the content does not parse"
    if m.target is None or positive(g, m.target):
        return False, "the target is not a negative context"
    arity = {}
    for e, seq in g.nu.items():
        arity.setdefault(g.rel[e], len(seq))
    if any(arity.get(h.rel[e], len(seq)) != len(seq) for e, seq in h.nu.items()):
        return False, "the content uses a relation name at another arity (Def 12.6-12.7, p.124)"
    return True, "negative context"


def _dc_plus(g: G, m: Move) -> Verdict:
    """Def 15.2 double cuts (p.162, 164): area(c1) = {c2}, in any context.
    Insertion reverses erasure, so c1 enters the target and c2 receives some
    of the target's direct contents. A vertex may move inward only with all
    its edges, or the result breaks dominating nodes (Def 12.5). A cut named
    with some of its contents is the subgraph of the cut alone (Def 12.10,
    p.132), so it is the selection's TOP elements that must be in the target."""
    if m.target is None:
        return False, "no target"
    X = expand(g, m.selection)
    if any(g.get_context(x) != m.target for x in tops(g, X)):
        return False, "the selection is not directly in the target"
    if not _nothing_dangles(g, X):
        return False, "a vertex would move inside its own edge's context"
    return True, "any context"


def _dc_minus(g: G, m: Move) -> Verdict:
    """Def 15.2 double cuts (p.162, 164): two cuts with area(c1) = {c2} may be erased, any context."""
    cuts = {c.id for c in g.Cut}
    if len(m.selection) != 1 or m.selection[0] not in cuts:
        return False, "select exactly the outer cut"
    inner = g.area.get(m.selection[0], frozenset())
    if len(inner) != 1 or next(iter(inner)) not in cuts:
        return False, "its area is not exactly one cut"
    return True, "a double cut"


def _it_plus(g: G, m: Move) -> Verdict:
    """Def 15.2 iteration (p.162, 164): a (not necessarily closed) subgraph in
    context c0 may be copied into any context c <= c0, c not inside it; no
    polarity condition, and c = c0 is allowed.

    The subgraph is the one the selection generates (Def 12.10, p.132: each
    edge's vertices belong to it), and the copy holds a copy of every one of
    its vertices: V′ := V×{1} ∪ V0×{2} (p.164). Until 2026-11-26 a vertex the
    selection left out was also accepted reused — the copied edge hooked onto
    the original — as one step; the author ruled that form conformed (R11).
    Reuse is now iteration with a link, then a merge (Def 16.6).

    ``links``: for a vertex v of the subgraph standing directly in c0, the copy
    of v may be joined by a fresh identity edge to a vertex w with wΘv and
    w ∈ area(c) — Dau's W_v and F (p.164).

    An edge hooked to a vertex standing in a context that ENCLOSES c0 is in no
    subgraph of c0: the subgraph would have to hold the vertex (V_e′ ⊆ V′),
    and each of its vertices stands in c0 or in one of its cuts (ctx(x) ∈
    Cut′ ∪ {⊤′}; Def 12.10, p.132). Until R21 (the author's ruling,
    2026-11-29) such an edge was accepted copied onto that same outer vertex,
    as Arisbe's reading. Dau's road is to add a vertex to the ligature in c0
    first (Def 12.14, p.137; taken in §25.2, p.288), which makes the edge part
    of a subgraph; ``derived_rules.iterate_and_join`` performs it."""
    if not m.selection:
        return False, "empty selection"
    X = expand(g, m.selection)
    c0 = _one_context(g, X)
    if c0 is None:
        return False, "the selection spans several contexts"
    if m.target is None or c0 not in ancestors(g, m.target):
        return False, "the target is not within the source context"
    if m.target in X:
        return False, "the target lies inside the selection"
    if _hooks_outside(g, X | completed(g, m.selection)):
        return False, OUTER_LINE
    if m.links:
        vertices = {v.id for v in g.V}
        W0 = {x for x in completed(g, m.selection) if x in vertices and g.get_context(x) == c0}
        if len(set(m.links)) != len(m.links):
            return False, "a link is named twice"
        for v, w in m.links:
            if v not in W0:
                return False, "a link starts from no vertex of the subgraph in its own context"
            if w not in vertices or g.get_context(w) != m.target:
                return False, "a link ends at no vertex in the target context"
            if not theta(g, w, v):
                return False, "a link joins two vertices that are not Θ-related (Def 15.1, p.161)"
        return True, "target within the source context; each link reaches a Θ-related vertex there"
    return True, "target within the source context"


OUTER_LINE = ("an edge hooks a vertex standing outside the selection's context, so no subgraph "
              "of that context holds it (Def 12.10, p.132); add a vertex to the ligature first "
              "(Def 12.14, p.137)")


def _hooks_outside(g: G, X: set) -> bool:
    """Whether an edge of X has a vertex that is not in X."""
    return any(v not in X for e in X if e in g.nu for v in g.nu[e])


def _iterate_vertex(g: G, m: Move) -> Verdict:
    """Def 15.2 iteration, second clause (p.162): "If v ∈ V is a vertex, and
    if c ≤ ctx(v) is a cut, then a new vertex w and an identity edge between
    v and w may be inserted into c." No polarity condition."""
    if len(m.selection) != 1 or m.selection[0] not in {v.id for v in g.V}:
        return False, "the second iteration clause names one vertex"
    if m.target is None or m.target == g.sheet:
        return False, "the target must be a cut (p.162: c is a cut)"
    if g.get_context(m.selection[0]) not in ancestors(g, m.target):
        return False, "the target is not within the vertex's context"
    return True, "a cut within the vertex's context"


def _it_minus(g: G, m: Move) -> Verdict:
    """Def 15.2 deiteration (p.162, 164): a subgraph may be erased if it could
    have been inserted by iteration. So the candidate is what ONE iteration
    inserts into its context c (the author's ruling R13, 2026-11-28, the
    mirror of R11):

    * a copy of a subgraph G0, disjoint from it, standing in a context c1
      enclosing (or equal to) c — same kinds, relation names and constant
      labels, same nesting, each edge reaching the copy of its source's
      vertex. The copy holds a copy of every vertex of G0 (p.164), and G0
      holds every vertex of its edges (Def 12.10, p.132), so no edge of the
      copy hooks a vertex outside the candidate;
    * together with the identity edges the rule itself adds, F = {e_v,w}
      (p.164): each from a vertex w ∈ area(c) outside the copy to the copy of
      a vertex v of G0 standing in c1, with wΘv — Θ taken in the graph before
      the iteration, which is this one without the candidate.

    Until R13 an edge of the candidate could also hook the very vertex its
    source hooks in c1 itself ("a reused line"), which no single iteration
    inserts: iteration copies that vertex. That form is iteration, link and
    merge, and its inverse is the derived rule ``deiterate_joined``. With it
    went a looser match that let a candidate's vertex stand for a line the
    candidate's own edge hooks. And a candidate holding an identity edge to a
    vertex outside it was left unjudged; it is judged now, as F.

    Until R21 (2026-11-29) an edge of the candidate could still hook a vertex
    standing in a context that ENCLOSES c1, where the source's edge hooks that
    very vertex — the inverse of the outer-line form IT+ accepted. No subgraph
    holds such an edge, so no iteration inserted it; its inverse is
    ``deiterate_joined`` too."""
    if not m.selection:
        return False, "empty selection"
    X = expand(g, m.selection)
    c = _one_context(g, X)
    if c is None:
        return False, "the selection spans several contexts"
    if not _nothing_dangles(g, X):
        return False, "erasing it would leave an edge behind"
    found = _source_of_copy(g, X, c)
    if found is None:
        return None, "not judged: the IT- search budget was exceeded"
    return (True, "a source exists") if found else (False, "no source of which this is a copy")


def _link_shaped(g: G, X: set, c: str) -> List[str]:
    """The identity edges of the candidate that may be iteration's own links:
    directly in c, ν(e) = (v′, w) with v′ in the candidate and w outside it,
    both standing in c (Def 15.2, p.164: ν′(e_v,w) = ((v, 2), (w, 1)),
    e ∈ area(c), w ∈ area(c), ctx(v) = ctx(G0) — so the copy of v stands in c).

    Until 2026-11-29 this read the link the other way, (w, v′), as the version
    of 13 September 2006 has it; the author ruled the 2008 text (R20). An edge
    scribed (w, v′) is turned first, by ORIENT_IDENTITY."""
    vertices = {v.id for v in g.V}
    return sorted(e for e in X if e in g.nu and g.rel.get(e) == "=" and len(g.nu[e]) == 2
                  and g.get_context(e) == c
                  and g.nu[e][1] in vertices and g.nu[e][1] not in X
                  and g.nu[e][0] in X and g.nu[e][0] != g.nu[e][1]
                  and g.get_context(g.nu[e][0]) == c and g.get_context(g.nu[e][1]) == c)


def _source_of_copy(g: G, X: set, c: str) -> Optional[bool]:
    vmap = {v.id: v for v in g.V}
    cuts = {k.id for k in g.Cut}
    shaped = _link_shaped(g, X, c)
    before = remove(g, X) if shaped else None      # the graph the iteration was applied to
    budget = [IT_MINUS_BUDGET]
    # An identity edge shaped like a link may also be an ordinary edge of the
    # copy; every reading is tried, the one with the most links first.
    for n in range(len(shaped), -1, -1):
        for links in combinations(shaped, n):
            body = X - set(links)
            order = (sorted((x for x in body if x in cuts), key=lambda x: len(ancestors(g, x)))
                     + sorted(x for x in body if x in vmap) + sorted(x for x in body if x in g.nu))

            def joined(f, links=links):
                return all(theta(before, g.nu[e][1], f[g.nu[e][0]]) for e in links)

            for c1 in ancestors(g, c):
                if _extend(g, X, body, order, 0, {}, c, c1, vmap, cuts, budget, joined):
                    return True
                if budget[0] < 0:
                    return None
    return False


def _same_kind(g, x, y, vmap, cuts, body, f) -> bool:
    if x in cuts:
        return y in cuts
    if x in vmap:
        return y in vmap and vmap[x].is_generic == vmap[y].is_generic \
            and vmap[x].label == vmap[y].label
    if y not in g.nu or g.rel[x] != g.rel[y] or len(g.nu[x]) != len(g.nu[y]):
        return False
    # every vertex of a copied edge is in the copy (Def 12.10, p.132; R21)
    return all(v in body and f.get(v) == w for v, w in zip(g.nu[x], g.nu[y]))


def _extend(g, X, body, order, i, f, c, c1, vmap, cuts, budget, joined) -> bool:
    if i == len(order):
        return all(set(g.area.get(f[x], ())) == {f[y] for y in g.area.get(x, ())}
                   for x in order if x in cuts) and joined(f)
    x = order[i]
    px = g.get_context(x)
    py = c1 if px == c else f.get(px)
    if py is None:
        return False
    used = set(f.values())
    for y in sorted(g.area.get(py, ())):
        budget[0] -= 1
        if budget[0] < 0:
            return False
        if y in X or y in used or not _same_kind(g, x, y, vmap, cuts, body, f):
            continue
        f[x] = y
        if _extend(g, X, body, order, i + 1, f, c, c1, vmap, cuts, budget, joined):
            return True
        del f[x]
    return False


def _vertex_ins(g: G, m: Move) -> Verdict:
    """Def 15.2 inserting a vertex (p.162, 163): an isolated vertex may be inserted in ANY context."""
    return (True, "any context") if m.target is not None else (False, "no target")


def _vertex_era(g: G, m: Move) -> Verdict:
    """Def 15.2 erasing a vertex (p.162, 163): an isolated vertex may be
    erased from ANY context. This is the GENERIC vertex's rule. An isolated
    constant vertex goes by Def 24.10's Existence of Constants rule (p.269),
    which says so of a vertex "with ρ(v) = C" and is judged by
    ``_constant_existence``; until 2026-11-26 this judge passed both, and its
    own docstring said it should not."""
    if len(m.selection) != 1 or m.selection[0] not in {v.id for v in g.V}:
        return False, "not a single vertex"
    if _constant_of(g, m.selection[0]) is not None:
        return False, ("a constant vertex is erased by the Existence of Constants "
                       "rule (Def 24.10, p.269), not by the vertex rule")
    if edges_on(g, m.selection[0]):
        return False, "the vertex is not isolated"
    return True, "an isolated vertex, any context"


def _constant_of(g: G, vid: str) -> Optional[str]:
    """ρ(v) where it is a constant name, else None (a generic vertex, ρ(v) = ∗)."""
    v = next((x for x in g.V if x.id == vid), None)
    return None if v is None or v.is_generic or not v.label else v.label


def _constant_existence(g: G, m: Move) -> Verdict:
    """Def 24.10, the existence of objects rule (p.269; "Existence of Constants
    Rule" in the version of 2006).

    "Let C be a constant name. In each context c, we may add a fresh vertex v
    with ρ(v) = C. Vice versa, if v is an isolated vertex with ρ(v) = C v may
    be erased from c."

    One rule, two directions, told apart by what the move names: a selected
    vertex is the erasure; a target context and a name (``content``, the bare
    constant name) is the insertion. No polarity condition either way."""
    if m.selection:
        if len(m.selection) != 1 or m.selection[0] not in {v.id for v in g.V}:
            return False, "the erasure names one vertex (p.269)"
        v = m.selection[0]
        if _constant_of(g, v) is None:
            return False, "ρ(v) is not a constant name; a generic vertex goes by Def 15.2 (p.164)"
        if edges_on(g, v):
            return False, "the vertex is not isolated (p.269)"
        return True, "an isolated vertex with ρ(v) = C, any context (p.269)"
    if m.target is None:
        return False, "the insertion names a context (p.269)"
    if not m.content:
        return False, "the insertion names a constant C (p.269)"
    return True, "a fresh vertex with ρ(v) = C, any context (p.269)"


def _constant_identity(g: G, m: Move) -> Verdict:
    """Def 24.10, the object identity rule (p.269; "Constant Identity Rule" in
    the version of 2006), as the author ruled its text on 2026-11-25 — both
    versions print "ν(id) = (ve, vf)" and "into d", carried over from the
    functional property rule above it:

    "Let v, w be vertices with ρ(v) = ρ(w) = C ∈ C. Let c be a context with
    c ≤ ctx(v) and c ≤ ctx(w). Then arbitrary identity-edges id with
    ν(id) = (v, w) may be inserted into c or erased from c."

    Two selected vertices and a target context is the insertion; one selected
    identity link is the erasure. Read with v ≠ w: the rule joins two
    vertices, and a loop on one vertex is neither offered by the engine nor
    judged legal here — a limit of this judge, not a claim about the book.
    For the erasure, c ≤ ctx(v), ctx(w) is what Def 12.5 already gives any
    edge, so the conditions that bite are the link's kind and its ends' names."""
    sel = tuple(dict.fromkeys(m.selection))
    vids = {v.id for v in g.V}
    if len(sel) == 1 and sel[0] in g.nu:
        e = sel[0]
        if g.rel.get(e) != "=" or len(set(g.nu[e])) != 2:
            return False, "not an identity link between two vertices (p.269)"
        names = {_constant_of(g, x) for x in g.nu[e]}
        if None in names or len(names) != 1:
            return False, "ρ(v) = ρ(w) = C fails for the link's ends (p.269)"
        return True, "an identity link between two vertices named C (p.269)"
    if len(sel) == 2 and set(sel) <= vids:
        v, w = sel
        if _constant_of(g, v) is None or _constant_of(g, v) != _constant_of(g, w):
            return False, "ρ(v) = ρ(w) = C fails (p.269)"
        if m.target is None:
            return False, "the insertion names a context c (p.269)"
        if g.get_context(v) not in ancestors(g, m.target) or \
                g.get_context(w) not in ancestors(g, m.target):
            return False, "c ≤ ctx(v) and c ≤ ctx(w) fails (p.269)"
        return True, "ρ(v) = ρ(w) = C and c ≤ ctx(v), ctx(w) (p.269)"
    return False, "names two vertices and a context, or one identity link (p.269)"


def _ins_edge(g: G, m: Move) -> Verdict:
    """Def 15.2 insertion, p.163: erasing an edge keeps its vertices
    (V^(e) := V), and "G is derived from G^(e) by inserting the edge e into
    the context c" — so the inverse inserts an edge onto vertices already
    present, in a negative context. The selection is the edge's vertices in
    argument order, ν(e), where a vertex may recur; the content is its
    relation name, κ(e).

    The result must be an EGI: the edge's context lies within each of its
    vertices' contexts (Def 12.5, p.123), and a relation name keeps the one
    arity it has (Def 12.6-12.7, p.124), which for identity is two. Until
    2026-11-27 this read exactly one vertex and an EGIF edge on the host's
    bound label; nothing could perform the move then."""
    if m.target is None or positive(g, m.target):
        return False, "the target is not a negative context"
    vertices = {v.id for v in g.V}
    if not m.selection or any(v not in vertices for v in m.selection):
        return False, "select the existing vertices the edge hooks onto"
    if not m.content:
        return False, "no relation name"
    reach = ancestors(g, m.target)
    if any(g.get_context(v) not in reach for v in m.selection):
        return False, "each vertex's context must enclose the target (Def 12.5)"
    arity = {"=": 2}
    for e, seq in g.nu.items():
        arity.setdefault(g.rel[e], len(seq))
    if arity.get(m.content, len(m.selection)) != len(m.selection):
        return False, "the relation name has another arity (Def 12.6-12.7, p.124)"
    return True, "an edge onto existing vertices, negative context"


def _orient_identity(g: G, m: Move) -> Verdict:
    """Def 12.14 (Transformation Rules for Ligatures, p.137), changing the
    orientation of an identity-edge:

    "Let e ∈ E^id be an identity-edge with ν(e) = (v1, v2). Let G′ := … with
    ν′(f) = ν(f) for f ≠ e, and ν′(e) = (v2, v1). Then we say that G′ is
    obtained from G by changing the orientation of the identity-edge e."

    No condition on context or polarity, and none that v1 ≠ v2: a loop turned
    is the graph it was."""
    if len(m.selection) != 1 or m.selection[0] not in g.nu:
        return False, "Def 12.14 turns one identity-edge (p.137)"
    e = m.selection[0]
    if g.rel.get(e) != "=" or len(g.nu[e]) != 2:
        return False, "e is not an identity-edge: e ∈ E^id with ν(e) = (v1, v2) (p.137)"
    return True, "an identity-edge, in any context (p.137)"


def theta(g: G, v: str, w: str, without: Optional[str] = None) -> bool:
    """Def 15.1 (Θ, p.161), stated here from the book, not from the engine.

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
    """
    return _theta_one_way(g, v, w, without) or _theta_one_way(g, w, v, without)


def _theta_one_way(g: G, start: str, goal: str, without: Optional[str]) -> bool:
    if start == goal:
        return True                      # n = 1
    seen, stack = {start}, [start]
    while stack:
        cur = stack.pop()
        for e, seq in sorted(g.nu.items()):
            if e == without or g.rel.get(e) != "=" or len(seq) != 2 or cur not in seq:
                continue
            nxt = seq[1] if seq[0] == cur else seq[0]
            if nxt in seen or g.get_context(e) != g.get_context(nxt):
                continue                 # clause 3
            if g.get_context(cur) not in ancestors(g, g.get_context(nxt)):
                continue                 # clause 2: ctx(v_i) >= ctx(v_i+1)
            if nxt == goal:
                return True
            seen.add(nxt)
            stack.append(nxt)
    return False


def _move_branches(g: G, m: Move) -> Verdict:
    """Lemma 16.1 (Moving Branches along a Ligature in a Context, p.167-169).

    "Let va, vb ∈ V with vaΘvb and c := ctx(va) = ctx(vb), and let e be an
    edge such that the hook (e, i) is attached to va. Let G' be obtained from
    G by replacing va by vb on the hook (e, i) (see Def. 12.9). Then G and G'
    are provably equivalent."

    Three conditions, all on the selection: two vertices, one context, Θ.
    The lemma names no target — the context is fixed by ctx(va) = ctx(vb) —
    so a target cannot make the move illegal, and every target offered for one
    selection reads alike.

    A fourth condition comes from the proof (p.168-169), which deiterates a
    copy of vb against a vaΘvb that must still hold once the hook has moved:
    the hook moved may not sit on the join's only witness. The lemma says only
    "an edge e", so this asks whether SOME hook on either vertex qualifies —
    which is the same question the move itself is, since the selection does
    not name the hook.
    """
    vs = {v.id for v in g.V}
    if len(set(m.selection)) != 2 or not set(m.selection) <= vs:
        return False, "Lemma 16.1 is stated for two vertices (p.167)"
    va, vb = m.selection
    if g.get_context(va) != g.get_context(vb):
        return False, "the two vertices are not in one context: c := ctx(va) = ctx(vb) (p.167)"
    if not theta(g, va, vb):
        return False, "vaΘvb fails (Def 15.1, p.161: ctx(e_i) = ctx(v_i+1))"
    for src, dst in ((va, vb), (vb, va)):
        for e in edges_on(g, src):
            if theta(g, src, dst, without=e):
                return True, "two vertices, one context, vaΘvb, and a hook to move"
    return False, "every hook sits on the join's only witness (Lemma 16.1's proof, p.168-169)"


# --- the ligature and vertex rules (Lemmas 16.2-16.3, Defs 16.4/16.6) --------
#
# Written 2026-09-20. Until then these five were `judged=False`: legal() abstained,
# so the refusal layer scored none of their moves and only the soundness layer
# judged them at all. MOVE_BRANCHES sat in exactly that blind spot with an unsound
# move inside it for a whole arc, and was caught only by a 2.5-hour exhaustive
# sweep at the end. "The layers are quiet" is a question, not an answer.


def _ligature_vertices(g: G, m: Move, least: int) -> Optional[Tuple[str, ...]]:
    """The selection as vertices, or None if it is not `least`-or-more of them."""
    vs = {v.id for v in g.V}
    sel = tuple(dict.fromkeys(m.selection))
    if len(sel) < least or not set(sel) <= vs:
        return None
    return sel


def _identity_edges_within(g: G, W: set) -> List[str]:
    """Every identity edge both of whose ends lie in ``W`` — the ligature's F."""
    return [e for e in sorted(g.nu)
            if g.rel.get(e) == "=" and set(g.nu[e]) <= W and len(set(g.nu[e])) > 1]


def _connected_by_identity(g: G, W: Tuple[str, ...]) -> bool:
    """Is ``W`` one ligature — connected through identity edges among its own?"""
    F = _identity_edges_within(g, set(W))
    seen, stack = {W[0]}, [W[0]]
    while stack:
        cur = stack.pop()
        for e in F:
            ends = set(g.nu[e])
            if cur in ends:
                for w in ends - seen:
                    seen.add(w)
                    stack.append(w)
    return seen >= set(W)


def _named(g: G, vid: str) -> bool:
    v = next(x for x in g.V if x.id == vid)
    return not v.is_generic and bool(v.label)


def _extend_ligature(g: G, m: Move) -> Verdict:
    """Lemma 16.2 (Extending or Restricting a Ligature in a Context, p.170).

    "Let an EGI 𝔊 be given with a vertex v. Let V⁺ be a set of fresh vertices
    and E⁺ be a set of fresh edges ... obtained from 𝔊 such that all vertices
    v⁺ ∈ V⁺ and all edges e⁺ ∈ E⁺ are placed in the context ctx(v), and all
    edges e⁺ ∈ E⁺ are identity-edges between the vertices of {v} ∪ V⁺ such that
    we have vΘv⁺ for each v⁺ ∈ V⁺. Then 𝔊 and 𝔊' are provably equivalent."

    The lemma's only precondition on the *source* is that v be a vertex: every
    other clause governs what is built, which is the structure layer's business,
    not legality. In particular Dau does **not** require v to lie on an existing
    ligature — a lone vertex is a ligature of one, and the lemma extends it.
    The target names no context (ctx(v) fixes it), so it cannot make the move
    illegal.
    """
    sel = _ligature_vertices(g, m, 1)
    if sel is None or len(sel) != 1:
        return False, "Lemma 16.2 extends at one vertex v (p.170)"
    return True, "a vertex v: fresh material goes in ctx(v) with vΘv' (p.170)"


def _retract_ligature(g: G, m: Move) -> Verdict:
    """Lemma 16.3 (Retracting a Ligature in a Context, p.171).

    "Let (W,F) be a ligature which is placed in a context c, i.e., ctx(w) = c =
    ctx(f) for all w ∈ W and f ∈ F, and let w₀ ∈ W ... all vertices of W\\{w₀}
    and all edges of F are removed from c."

    Three conditions, all on the selection: W is two or more vertices; they are
    one connected ligature; and the **whole** ligature sits in one context —
    *edges included*, which is the clause an earlier arc found the engine
    ignoring (it collapsed along an identity edge deeper than both its vertices).

    A fourth comes from Def 24.10 (p.268-270): W\\{w₀} is *erased*, and these
    rules never erase a name. The lemma says only "let w₀ ∈ W", so it asks
    whether SOME survivor works — which leaves at most one named vertex in W.
    """
    sel = _ligature_vertices(g, m, 2)
    if sel is None:
        return False, "Lemma 16.3 retracts a ligature of two or more vertices (p.171)"
    if not _connected_by_identity(g, sel):
        return False, "the selection is not one connected ligature (p.171)"
    ctxs = {g.get_context(w) for w in sel}
    if len(ctxs) != 1:
        return False, "the vertices are not in one context: ctx(w) = c (p.171)"
    c = ctxs.pop()
    for e in _identity_edges_within(g, set(sel)):
        if g.get_context(e) != c:
            return False, "an identity edge lies outside c: ctx(f) = c fails (p.171)"
    if sum(1 for w in sel if _named(g, w)) > 1:
        return False, "no w₀ leaves W\\{w₀} nameless — erasing would take a name (Def 24.10, p.268)"
    return True, "a connected ligature, vertices and edges in one context, a lawful w₀"


def _rearrange_ligature(g: G, m: Move) -> Verdict:
    """Definition 16.4 / Corollary 16.5 (Rearranging Ligatures in a Context,
    p.172-173).

    "Let (W,F) be a ligature which is placed in a context c, i.e., ctx(w) = c =
    ctx(f) for all w ∈ W and f ∈ F ... The ligature (W,F) is replaced by a new
    ligature (W',F')." Cor 16.5: the result is provably equivalent, and the
    text summarises it as "A ligature in a context may be arbitrarily changed,
    as long as it keeps connected."

    Same precondition as Lemma 16.3 — it is proved by retracting then extending
    — so the same three clauses, and **no more**. In particular a constant in W
    does *not* make the move illegal: Cor 16.5 gives syntactic equivalence, so
    the replacement ligature still carries the name. Keeping the name is a
    postcondition on the result, not a precondition on the move. (A first draft
    of this oracle read Def 24.10 as forbidding a named vertex here and scored 8
    tier-A applications as SEVERE; the engine was right and the oracle was
    wrong — `*x (= x "a")` rearranges to `*x (= "a" x)`, which loses nothing.)
    """
    sel = _ligature_vertices(g, m, 2)
    if sel is None:
        return False, "Def 16.4 rearranges a ligature of two or more vertices (p.172)"
    if not _connected_by_identity(g, sel):
        return False, "the selection is not one connected ligature (p.172)"
    ctxs = {g.get_context(w) for w in sel}
    if len(ctxs) != 1:
        return False, "the vertices are not in one context: ctx(w) = c (p.172)"
    c = ctxs.pop()
    for e in _identity_edges_within(g, set(sel)):
        if g.get_context(e) != c:
            return False, "an identity edge lies outside c: ctx(f) = c fails (p.172)"
    return True, "a connected ligature wholly placed in one context (p.172)"


def _split_vertex(g: G, m: Move) -> Verdict:
    """Definition 16.6 (Splitting a Vertex, p.173-174).

    "Let v be a vertex in the context c₀ attached to hooks (e₁,i₁),…,(eₙ,iₙ),
    placed in contexts c₁,…,cₙ. Let c be a context such that c₀ ≥ c ≥ c₁,…,cₙ.
    Then ... In c, a new vertex v' and a new identity-edge between v and v' is
    inserted. On the hooks (e₁,i₁),…,(eₙ,iₙ), v is replaced by v'."

    The hooks are "some (not necessarily all)" of v's, so any non-empty subset
    of them is Dau's domain. The whole precondition is the sandwich on c: the
    target context must be enclosed by (or equal to) ctx(v), and must enclose
    (or equal) the context of every hook's edge.
    """
    if len(m.selection) != 1 or m.selection[0] not in {v.id for v in g.V}:
        return False, "Def 16.6 splits one vertex v (p.173)"
    v = m.selection[0]
    if not m.hooks:
        return False, "Def 16.6 moves at least one hook (p.173)"
    for e, i in m.hooks:
        if e not in g.nu or i >= len(g.nu[e]) or g.nu[e][i] != v:
            return False, "a named hook is not attached to v (p.173)"
    if m.target is None or m.target not in all_areas(g):
        return False, "the target is not a context"
    if g.get_context(v) not in ancestors(g, m.target):
        return False, "c ≤ c₀ fails: the target is not enclosed by ctx(v) (p.173)"
    for e, _i in m.hooks:
        if m.target not in ancestors(g, g.get_context(e)):
            return False, "cₖ ≤ c fails: a hook's edge is not enclosed by the target (p.173)"
    return True, "c₁,…,cₙ ≤ c ≤ c₀ — Def 16.6's sandwich holds (p.173)"


def _merge_vertices(g: G, m: Move) -> Verdict:
    """Definition 16.6 (Merging two Vertices, p.174).

    "Let e ∈ E^id be an identity edge with ν(e) = (v₁, v₂) such that ctx(v₁) ≥
    ctx(e) = ctx(v₂). Then v₂ may be merged into v₁, i.e., v₂ and e are erased
    and, for every edge e ∈ E, e|ᵢ = v₂ is replaced by e|ᵢ = v₁."

    (The version of 2006 had the last clause the other way round — "e|ᵢ = v₁
    is replaced by e|ᵢ = v₂" — against its own "v₂ … erased"; 2008 corrects
    it, in the direction this was always read.)

    **The edge has a way round and the rule reads it** (the author's ruling of
    2026-11-30, R27): ν(e) = (v₁, v₂), and it is v₂ — the vertex at the second
    end — that goes. Until then an edge was taken whichever way it ran, which
    with a rule that turns an edge (Def 12.14, p.137) is "turn, then merge"
    accepted as one step. Def 16.6's split scribes ν′(e′) = (v, v′), so the
    merge that undoes a split erases the new vertex with no turn.

    ``ctx(e) ≤ ctx(v₁)`` is already guaranteed by Def 12.5 for any EGI, so the
    clause that bites is **ctx(e) = ctx(v₂)**: the identity edge must sit in the
    very context of the vertex being merged away. Collapsing along an edge
    deeper than its vertices is what an earlier arc found the engine doing.

    Def 24.10 (p.268-270) again: v₂ is *erased*, so it may not carry a name
    that would be lost with it. **Where v₁ carries the same constant nothing
    is lost,** and the merge stands (the author's ruling of 2026-11-25, R2:
    Def 16.6's merge covers two vertices carrying one constant; §24.4, p.273,
    carries the Chapter 16 results over "as long as we do not change the set
    of its labels"). It is the second half of joining two lines of one name,
    after the Constant Identity Rule has linked them.
    """
    sel = tuple(dict.fromkeys(m.selection))
    if len(sel) != 3:
        return False, "Def 16.6 merging names v₁, v₂ and the identity edge e (p.174)"
    v1, v2, e = sel
    if e not in g.nu or g.rel.get(e) != "=" or len(set(g.nu[e])) != 2:
        return False, "e is not a two-ended identity edge (p.174)"
    if {v1, v2} != set(g.nu[e]):
        return False, "v₁ and v₂ are not e's own ends (p.174)"
    if tuple(g.nu[e]) != (v1, v2):
        return False, ("ν(e) = (v₂, v₁): Def 16.6 names ν(e) = (v₁, v₂) and erases v₂ (p.174), "
                       "so the vertex at e's first end is not merged away along it — turn the "
                       "edge first (ORIENT_IDENTITY, Def 12.14, p.137)")
    if g.get_context(e) != g.get_context(v2):
        return False, "ctx(e) = ctx(v₂) fails — the edge is not in v₂'s context (p.174)"
    if g.get_context(e) not in ancestors(g, g.get_context(e)) or \
            g.get_context(v1) not in ancestors(g, g.get_context(e)):
        return False, "ctx(v₁) ≥ ctx(e) fails (p.174)"
    if _named(g, v2) and _constant_of(g, v1) != _constant_of(g, v2):
        return False, "v₂ is erased and carries a name v₁ does not (Def 24.10, p.268)"
    return True, "an identity edge with ctx(v₁) ≥ ctx(e) = ctx(v₂) (p.174)"


_LEGAL = {"ERA": _era, "INS": _ins, "DC+": _dc_plus, "DC-": _dc_minus, "IT+": _it_plus,
          "ITERATE_VERTEX": _iterate_vertex,
          "IT-": _it_minus, "VERTEX_INS": _vertex_ins, "VERTEX_ERA": _vertex_era,
          "INS_EDGE": _ins_edge, "MOVE_BRANCHES": _move_branches,
          "CONSTANT_EXISTENCE": _constant_existence, "CONSTANT_IDENTITY": _constant_identity,
          "ORIENT_IDENTITY": _orient_identity,
          "EXTEND_LIGATURE": _extend_ligature, "RETRACT_LIGATURE": _retract_ligature,
          "REARRANGE_LIGATURE": _rearrange_ligature, "SPLIT_VERTEX": _split_vertex,
          "MERGE_VERTICES": _merge_vertices}


# -- licensed results ----------------------------------------------------------

def _g(g, *, V, E, nu, Cut, area, rel) -> G:
    """Build a result graph. The B-min maps (spec §5.2) travel with every
    element that survives: sort and quotation are kept for surviving vertices
    and cuts.

    Neither the alphabet nor rho is passed. Both are DERIVED by the core from
    the ink it is handed (egi_core_dau.__post_init__, 2026-09-24), so anything
    passed here would be discarded; a constant travels in its own Vertex's
    ``label``/``is_generic``, which every caller below already carries across.
    This used to hand over a pruned rho and an alphabet grown by a ``_alphabet``
    helper — both now deleted rather than left in place looking load-bearing."""
    vids, cids = {v.id for v in V}, {c.id for c in Cut}
    return G(V=frozenset(V), E=frozenset(E), nu=frozendict(nu), sheet=g.sheet,
             Cut=frozenset(Cut), area=frozendict({k: frozenset(v) for k, v in area.items()}),
             rel=frozendict(rel),
             sort=frozendict({k: s for k, s in g.sort.items() if k in vids}),
             quotation=frozendict({k: q for k, q in g.quotation.items() if k in cids and q in vids}))


def remove(g: G, X) -> G:
    X = set(X)
    return _g(g, V=[v for v in g.V if v.id not in X], E=[e for e in g.E if e.id not in X],
              nu={e: s for e, s in g.nu.items() if e not in X},
              Cut=[c for c in g.Cut if c.id not in X],
              area={k: set(v) - X for k, v in g.area.items() if k not in X},
              rel={e: r for e, r in g.rel.items() if e not in X})


def insert(g: G, target: str, text: str) -> G:
    h = parse_egif(text)
    p = "ins:{}".format
    area = {k: set(v) for k, v in g.area.items()}
    area.setdefault(target, set()).update(p(x) for x in h.area.get(h.sheet, ()))
    for c in h.Cut:
        area[p(c.id)] = {p(x) for x in h.area.get(c.id, ())}
    return _g(g, V=[*g.V, *(Vertex(p(v.id), label=v.label, is_generic=v.is_generic) for v in h.V)],
              E=[*g.E, *(Edge(p(e.id)) for e in h.E)],
              nu={**g.nu, **{p(e): tuple(p(v) for v in s) for e, s in h.nu.items()}},
              Cut=[*g.Cut, *(CutEl(p(c.id)) for c in h.Cut)], area=area,
              rel={**g.rel, **{p(e): r for e, r in h.rel.items()}})


def double_cut(g: G, S, target: str) -> G:
    # A cut named with some of its contents is the subgraph of the cut alone
    # (Def 12.10, p.132): only the selection's top elements move inward.
    S = set(tops(g, expand(g, S)))
    area = {k: set(v) for k, v in g.area.items()}
    area[target] = (area.get(target, set()) - S) | {"dc:outer"}
    area["dc:outer"], area["dc:inner"] = {"dc:inner"}, S
    return _g(g, V=g.V, E=g.E, nu=g.nu, Cut=[*g.Cut, CutEl("dc:outer"), CutEl("dc:inner")],
              area=area, rel=g.rel)


def erase_double_cut(g: G, c1: str) -> G:
    (c2,) = g.area[c1]
    c0 = g.get_context(c1)
    area = {k: set(v) for k, v in g.area.items() if k not in (c1, c2)}
    area[c0] = (area[c0] - {c1}) | set(g.area.get(c2, ()))
    return _g(g, V=g.V, E=g.E, nu=g.nu, Cut=[c for c in g.Cut if c.id not in (c1, c2)],
              area=area, rel=g.rel)


def add_vertex(g: G, target: str, constant: Optional[str] = None) -> G:
    """A fresh isolated vertex in ``target``: generic, or named ``constant``."""
    area = {k: set(v) for k, v in g.area.items()}
    area.setdefault(target, set()).add("hd:new")
    new = Vertex("hd:new") if constant is None else Vertex("hd:new", label=constant, is_generic=False)
    return _g(g, V=[*g.V, new], E=g.E, nu=g.nu, Cut=g.Cut, area=area, rel=g.rel)


def add_edge(g: G, relation: str, hooks, target: str) -> G:
    """A fresh edge named ``relation`` in ``target``, on vertices already in
    ``g``, in the order given: ν(e) = hooks (Def 15.2, p.163)."""
    area = {k: set(x) for k, x in g.area.items()}
    area.setdefault(target, set()).add("ie:new")
    return _g(g, V=g.V, E=[*g.E, Edge("ie:new")], nu={**g.nu, "ie:new": tuple(hooks)},
              Cut=g.Cut, area=area, rel={**g.rel, "ie:new": relation})


def add_identity_link(g: G, v: str, w: str, target: str) -> G:
    """A fresh identity link with ν(id) = (v, w) in ``target``."""
    area = {k: set(x) for k, x in g.area.items()}
    area.setdefault(target, set()).add("ci:new")
    return _g(g, V=g.V, E=[*g.E, Edge("ci:new")], nu={**g.nu, "ci:new": (v, w)}, Cut=g.Cut,
              area=area, rel={**g.rel, "ci:new": "="})


def iterate(g: G, S, target: str, links=()) -> G:
    """Copy expand(S) into target; an edge of the copy whose vertex is outside
    it keeps that vertex. Each link (v, w) adds an identity edge from the copy
    of v to w, in target: ν′(e_v,w) = ((v, 2), (w, 1)) (Def 15.2, p.164)."""
    X = expand(g, S)
    p = "it:{}".format
    vmap = {v.id: v for v in g.V}
    cuts = {c.id for c in g.Cut}
    area = {k: set(v) for k, v in g.area.items()}
    for x in X:
        if x in cuts:
            area.setdefault(p(x), set())
    for x in X:
        parent = g.get_context(x)
        area.setdefault(target if parent not in X else p(parent), set()).add(p(x))
    fresh = {f"it:link:{i}": (p(v), w) for i, (v, w) in enumerate(links)}
    area.setdefault(target, set()).update(fresh)
    return _g(g, V=[*g.V, *(Vertex(p(x), label=vmap[x].label, is_generic=vmap[x].is_generic)
                         for x in X if x in vmap)],
              E=[*g.E, *(Edge(p(x)) for x in X if x in g.nu), *(Edge(e) for e in fresh)],
              nu={**g.nu, **{p(x): tuple(p(v) if v in X else v for v in g.nu[x])
                             for x in X if x in g.nu}, **fresh},
              Cut=[*g.Cut, *(CutEl(p(x)) for x in X if x in cuts)], area=area,
              rel={**g.rel, **{p(x): g.rel[x] for x in X if x in g.nu},
                   **{e: "=" for e in fresh}})


def iterate_vertex(g: G, v: str, target: str, outward: bool = True) -> G:
    """A fresh generic vertex in ``target`` and an identity edge joining it to
    ``v``, also in ``target`` (Def 15.2, second iteration clause, p.162)."""
    area = {k: set(x) for k, x in g.area.items()}
    area.setdefault(target, set()).update({"iv:new", "iv:id"})
    return _g(g, V=[*g.V, Vertex("iv:new")], E=[*g.E, Edge("iv:id")],
              nu={**g.nu, "iv:id": (v, "iv:new") if outward else ("iv:new", v)},
              Cut=g.Cut, area=area, rel={**g.rel, "iv:id": "="})


# -- Chapter 16: the ligature rules, splitting and merging -----------------------
#
# Built since 2026-11-29. Until then the kernel built no result for these six
# and accepted on counts, so a result with the right counts and the wrong hooks
# was certified — and one was: a rearrangement that scribed on the sheet an
# identity that stood only under a cut.

def _ligature_edges(g: G, W, c: str) -> List[str]:
    """F, for a ligature named by its vertices: every identity edge placed in
    ``c`` both of whose ends lie in ``W``, a loop included. Dau takes (W, F)
    as given; a move names W only, and this is the F it is read with."""
    W = set(W)
    return [e for e in sorted(g.nu)
            if g.rel.get(e) == "=" and len(g.nu[e]) == 2 and set(g.nu[e]) <= W
            and g.get_context(e) == c]


def _joined(nodes, pairs) -> bool:
    """Is every node reached from the first through ``pairs``?"""
    nodes = list(nodes)
    seen, stack = {nodes[0]}, [nodes[0]]
    while stack:
        cur = stack.pop()
        for a, b in pairs:
            for nxt in ((b,) if a == cur else ()) + ((a,) if b == cur else ()):
                if nxt not in seen:
                    seen.add(nxt)
                    stack.append(nxt)
    return seen >= set(nodes)


def move_branch(g: G, e: str, i: int, vb: str) -> G:
    """Lemma 16.1 (p.167): v_a replaced by v_b on the hook (e, i)."""
    seq = list(g.nu[e])
    seq[i] = vb
    return _g(g, V=g.V, E=g.E, nu={**g.nu, e: tuple(seq)}, Cut=g.Cut, area=g.area, rel=g.rel)


def extend_ligature(g: G, v: str, fresh: int, links) -> G:
    """Lemma 16.2 (p.170): ``fresh`` new generic vertices and one new identity
    edge per pair in ``links``, all placed in ctx(v). A pair names its ends by
    number: 0 is v, 1…``fresh`` the new vertices."""
    c = g.get_context(v)
    names = [v] + [f"ex:v{k}" for k in range(1, fresh + 1)]
    edges = {f"ex:e{k}": (names[a], names[b]) for k, (a, b) in enumerate(links)}
    area = {k: set(x) for k, x in g.area.items()}
    area.setdefault(c, set()).update(names[1:], edges)
    return _g(g, V=[*g.V, *(Vertex(n) for n in names[1:])], E=[*g.E, *(Edge(e) for e in edges)],
              nu={**g.nu, **edges}, Cut=g.Cut, area=area,
              rel={**g.rel, **{e: "=" for e in edges}})


def retract_ligature(g: G, W, w0: str) -> G:
    """Lemma 16.3 (p.171): W without w0, and F, are removed, and every hook that
    stood on a vertex of W stands on w0."""
    W = set(W)
    gone = (W - {w0}) | set(_ligature_edges(g, W, g.get_context(w0)))
    return _g(g, V=[x for x in g.V if x.id not in gone], E=[e for e in g.E if e.id not in gone],
              nu={e: tuple(w0 if x in W else x for x in s) for e, s in g.nu.items() if e not in gone},
              Cut=g.Cut, area={k: set(x) - gone for k, x in g.area.items()},
              rel={e: r for e, r in g.rel.items() if e not in gone})


def rearrange_ligature(g: G, W, new, links, hooks) -> G:
    """Def 16.4 (p.172): (W, F) replaced by a new ligature (W′, F′) in the
    same context. ``new`` gives W′, one entry per vertex — None for a generic
    vertex, else its constant; ``links`` gives F′ as pairs of positions in
    ``new``; ``hooks`` says, for each hook (e, i) that stood on a vertex of W,
    the position of the vertex of W′ it now stands on."""
    W = set(W)
    c = g.get_context(next(iter(W)))
    gone = W | set(_ligature_edges(g, W, c))
    names = [f"ra:v{k}" for k in range(len(new))]
    edges = {f"ra:e{k}": (names[a], names[b]) for k, (a, b) in enumerate(links)}
    nu = {e: tuple(names[hooks[(e, i)]] if x in W else x for i, x in enumerate(s))
          for e, s in g.nu.items() if e not in gone}
    area = {k: set(x) - gone for k, x in g.area.items()}
    area.setdefault(c, set()).update(names, edges)
    return _g(g, V=[*(x for x in g.V if x.id not in gone),
                    *(Vertex(n) if name is None else Vertex(n, label=name, is_generic=False)
                      for n, name in zip(names, new))],
              E=[*(e for e in g.E if e.id not in gone), *(Edge(e) for e in edges)],
              nu={**nu, **edges}, Cut=g.Cut, area=area,
              rel={**{e: r for e, r in g.rel.items() if e not in gone},
                   **{e: "=" for e in edges}})


def turn_identity_edge(g: G, e: str) -> G:
    """Def 12.14 (p.137): ν′(e) = (v2, v1), and nothing else changes."""
    return _g(g, V=g.V, E=g.E, nu={**g.nu, e: tuple(g.nu[e][::-1])}, Cut=g.Cut, area=g.area,
              rel=g.rel)


def split_vertex(g: G, v: str, hooks, target: str, named: bool = False) -> G:
    """Def 16.6 (p.173): a new vertex v′ and a new identity edge with
    ν(e′) = (v, v′), both in ``target``; on each hook named, v′ replaces v.
    v′ is generic — or, with ``named``, carries v's own constant (the author's
    ruling of 2026-11-28; §24.4, p.273)."""
    old = next(x for x in g.V if x.id == v)
    twin = Vertex("sp:new", label=old.label, is_generic=False) if named else Vertex("sp:new")
    nu = {e: list(s) for e, s in g.nu.items()}
    for e, i in hooks:
        nu[e][i] = "sp:new"
    nu["sp:id"] = [v, "sp:new"]
    area = {k: set(x) for k, x in g.area.items()}
    area.setdefault(target, set()).update({"sp:new", "sp:id"})
    return _g(g, V=[*g.V, twin], E=[*g.E, Edge("sp:id")],
              nu={e: tuple(s) for e, s in nu.items()}, Cut=g.Cut, area=area,
              rel={**g.rel, "sp:id": "="})


def merge_into(g: G, v1: str, v2: str, e: str) -> G:
    """Def 16.6 (p.174): v2 and the identity edge e are erased, and v1 stands
    on every hook v2 stood on."""
    gone = {v2, e}
    return _g(g, V=[x for x in g.V if x.id != v2], E=[x for x in g.E if x.id != e],
              nu={f: tuple(v1 if x == v2 else x for x in s) for f, s in g.nu.items() if f != e},
              Cut=g.Cut, area={k: set(x) - gone for k, x in g.area.items()},
              rel={f: r for f, r in g.rel.items() if f != e})


def completed(g: G, S) -> set:
    """S with every vertex in ctx(S) that an edge of expand(S) reaches — the
    Def 12.10 (p.132) subgraph S generates (V_e ⊆ V′)."""
    X = expand(g, S)
    c0 = g.get_context(tops(g, X)[0])
    return set(S) | {v for e in X if e in g.nu for v in g.nu[e] if g.get_context(v) == c0}


# Each function below gives the licensed results of one rule's move, as
# (results, why): every result the rule licenses — or, for the two rules that
# license an unbounded family, the one member the step's own result shows — and,
# where there is none, why not. ``h`` is the result being judged; only those
# two read it.

def _removed(g, m, h):
    return [remove(g, expand(g, m.selection))], ""


def _constant_existence_forms(g, m, h):
    return [remove(g, m.selection) if m.selection else add_vertex(g, m.target, m.content)], ""


def _constant_identity_forms(g, m, h):
    sel = tuple(dict.fromkeys(m.selection))
    if len(sel) == 1:
        return [remove(g, sel)], ""
    # The rule's hypothesis is symmetric in v and w, so the link may be scribed
    # either way round.
    v, w = sel
    return [add_identity_link(g, v, w, m.target), add_identity_link(g, w, v, m.target)], ""


def _iterate_vertex_forms(g, m, h):
    # "an identity edge between v and w" (p.162) names no orientation.
    return [iterate_vertex(g, m.selection[0], m.target),
            iterate_vertex(g, m.selection[0], m.target, outward=False)], ""


def _move_branches_forms(g, m, h):
    """One result per hook Lemma 16.1 lets move: the lemma names the two
    vertices and "an edge e", so the move does not say which hook, nor which
    of the two it leaves. The side condition is ``_move_branches``'s."""
    va, vb = m.selection
    return [move_branch(g, e, i, dst)
            for src, dst in ((va, vb), (vb, va))
            for e in edges_on(g, src) if theta(g, src, dst, without=e)
            for i, x in enumerate(g.nu[e]) if x == src], ""


def _retract_forms(g, m, h):
    """Lemma 16.3 says "let w0 ∈ W". A named vertex is the only one that may
    stay (Def 24.10, p.268: no name is erased); among generic vertices of one
    context every choice gives the same graph, so one is built."""
    W = _ligature_vertices(g, m, 2)
    w0 = next((w for w in W if _named(g, w)), W[0])
    return [retract_ligature(g, W, w0)], ""


def _split_forms(g, m, h):
    v = m.selection[0]
    forms = [split_vertex(g, v, m.hooks, m.target)]
    if _named(g, v):
        forms.append(split_vertex(g, v, m.hooks, m.target, named=True))
    return forms, ""


def _merge_forms(g, m, h):
    v1, v2, e = tuple(dict.fromkeys(m.selection))
    return [merge_into(g, v1, v2, e)], ""


def _ids(g: G):
    return {v.id for v in g.V}, set(g.nu), {c.id for c in g.Cut}


def _extension_shown(g, m, h):
    """Lemma 16.2 (p.170) licenses any network of fresh vertices and fresh
    identity edges, so the move names where and the result shows which. The
    fresh elements are read off ``h``, held to the lemma's conditions — "all
    vertices v⁺ ∈ V⁺ and all edges e⁺ ∈ E⁺ are placed in the context ctx(v),
    and all edges e⁺ ∈ E⁺ are identity-edges between the vertices of {v} ∪ V⁺
    such that we have vΘv⁺ for each v⁺ ∈ V⁺" — and that member is then built
    from ``g``, to be compared like any other licensed result."""
    v = m.selection[0]
    c = g.get_context(v)
    (gv, ge, gc), (hv, he, hc) = _ids(g), _ids(h)
    if not (gv <= hv and ge <= he and gc == hc):
        return [], "an extension keeps every element of the source (p.170: ν′ ⊇ ν, Cut′ := Cut)"
    fresh_v, fresh_e = sorted(hv - gv), sorted(he - ge)
    if not fresh_v and not fresh_e:
        return [], "nothing was added"
    number = {v: 0, **{x: k for k, x in enumerate(fresh_v, 1)}}
    for x in fresh_v:
        if _named(h, x) or h.get_context(x) != c:
            return [], "a fresh vertex is generic and is placed in ctx(v) (p.170)"
    for e in fresh_e:
        if h.rel.get(e) != "=" or len(h.nu[e]) != 2 or not set(h.nu[e]) <= set(number) \
                or h.get_context(e) != c:
            return [], "a fresh edge is an identity edge in ctx(v) between vertices of {v} ∪ V′ (p.170)"
    links = [(number[a], number[b]) for a, b in (h.nu[e] for e in fresh_e)]
    if not _joined(range(len(number)), links):
        return [], "vΘv′ fails for a fresh vertex (p.170)"
    return [extend_ligature(g, v, len(fresh_v), links)], ""


def _rearrangement_shown(g, m, h):
    """Def 16.4 (p.172) replaces (W, F) by any new ligature (W′, F′) placed in
    the same context, each hook that stood on a vertex of W now standing on a
    vertex of W′; Cor 16.5 (p.173): "a ligature in a context may be arbitrarily
    changed, as long as it keeps connected". So the move names (W, F) and the
    result shows (W′, F′), read off ``h`` and held to those conditions; the
    member is then built from ``g`` and compared. A vertex of W that ``h``
    keeps is a vertex of W′.

    The constants of W′ are those of W, each as often as before — stricter
    than §24.4's "as long as we do not change the set of its labels" (p.273),
    and nothing rearranges otherwise."""
    W = set(_ligature_vertices(g, m, 2))
    c = g.get_context(next(iter(W)))
    F = set(_ligature_edges(g, W, c))
    (gv, ge, gc), (hv, he, hc) = _ids(g), _ids(h)
    if (gv - hv) - W or (ge - he) - F or gc != hc:
        return [], "something outside the ligature was removed (Def 16.4, p.172)"
    new = sorted((W & hv) | (hv - gv))
    if not new or any(h.get_context(w) != c for w in new):
        return [], "the new ligature is placed in the context of the old (Def 16.4, p.172)"
    if sorted(str(_constant_of(g, w)) for w in W if _named(g, w)) != \
            sorted(str(_constant_of(h, w)) for w in new if _named(h, w)):
        return [], "the ligature's names changed (§24.4, p.273)"
    number = {w: k for k, w in enumerate(new)}
    links = [(number[a], number[b]) for a, b in (h.nu[e] for e in _ligature_edges(h, new, c))]
    if (he - ge) - set(_ligature_edges(h, new, c)):
        return [], "a fresh edge is not an identity edge of the new ligature (Def 16.4, p.172)"
    if not _joined(range(len(new)), links):
        return [], "the new ligature is not connected (Cor 16.5, p.173)"
    hooks = {}
    for e, seq in g.nu.items():
        if e in F:
            continue
        if e not in h.nu or len(h.nu[e]) != len(seq):
            return [], "an edge outside the ligature changed (Def 16.4, p.172)"
        for i, x in enumerate(seq):
            if x in W:
                if h.nu[e][i] not in number:
                    return [], "a hook left the ligature (Def 16.4, p.172: it is now " \
                               "connected to a vertex w′ ∈ W′)"
                hooks[(e, i)] = number[h.nu[e][i]]
    return [rearrange_ligature(g, W, [_constant_of(h, w) for w in new], links, hooks)], ""


# One builder per rule the kernel judges; ``tests`` hold the two sets equal.
LICENSED = {
    "ERA": _removed, "VERTEX_ERA": _removed, "IT-": _removed,
    "CONSTANT_EXISTENCE": _constant_existence_forms,
    "CONSTANT_IDENTITY": _constant_identity_forms,
    "INS": lambda g, m, h: ([insert(g, m.target, m.content)], ""),
    "INS_EDGE": lambda g, m, h: ([add_edge(g, m.content, m.selection, m.target)], ""),
    "DC+": lambda g, m, h: ([double_cut(g, m.selection, m.target)], ""),
    "DC-": lambda g, m, h: ([erase_double_cut(g, m.selection[0])], ""),
    "VERTEX_INS": lambda g, m, h: ([add_vertex(g, m.target)], ""),
    # IT+ has ONE licensed result since 2026-11-26: the copy of the whole
    # subgraph the selection generates, every vertex of it included (Def 15.2,
    # p.164). Until then each vertex the selection left out could also be
    # reused by the copy; the author ruled that form conformed (R11).
    "IT+": lambda g, m, h: ([iterate(g, completed(g, m.selection), m.target, m.links)], ""),
    "ITERATE_VERTEX": _iterate_vertex_forms,
    "ORIENT_IDENTITY": lambda g, m, h: ([turn_identity_edge(g, m.selection[0])], ""),
    "MOVE_BRANCHES": _move_branches_forms,
    "EXTEND_LIGATURE": _extension_shown,
    "RETRACT_LIGATURE": _retract_forms,
    "REARRANGE_LIGATURE": _rearrangement_shown,
    "SPLIT_VERTEX": _split_forms,
    "MERGE_VERTICES": _merge_forms,
}

# The two rules whose licensed results are an unbounded family: the member is
# read from the result being judged, so there is none to give without one.
SHOWN_BY_THE_RESULT = frozenset({"EXTEND_LIGATURE", "REARRANGE_LIGATURE"})


def licensed(g: G, m: Move, h: Optional[G] = None) -> Tuple[Optional[List[G]], str]:
    """The licensed results of a legal move, and — where there is none — why.
    None for a rule nothing builds, and for the two rules of
    ``SHOWN_BY_THE_RESULT`` when no result is given."""
    if m.rule not in LICENSED or (h is None and m.rule in SHOWN_BY_THE_RESULT):
        return None, ""
    return LICENSED[m.rule](g, m, h)


def acceptable(g: G, m: Move, h: Optional[G] = None) -> Optional[List[G]]:
    """Every licensed result of a legal move (see ``licensed``)."""
    return licensed(g, m, h)[0]


def expected(g: G, m: Move) -> Optional[G]:
    """The first licensed result, or None where none is built without the
    step's own result."""
    forms = acceptable(g, m)
    return forms[0] if forms else None


def maps_carried(g: G, h: G) -> List[str]:
    """The B-min maps must survive the step for every element that survives.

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
    travelling alongside it."""
    out = []
    hv, hc = {v.id for v in h.V}, {c.id for c in h.Cut}
    rho = [v for v, c in g.rho.items() if c is not None and v in hv and h.rho.get(v) != c]
    if rho:
        out.append(f"rho lost for {len(rho)} vertex" + ("es" if len(rho) > 1 else ""))
    if [v for v, s in g.sort.items() if v in hv and h.sort.get(v) != s]:
        out.append("sort lost")
    if [c for c, q in g.quotation.items() if c in hc and h.quotation.get(c) != q]:
        out.append("quotation lost")
    return out


# -- checking one step (calculus-conformance specification §3.2) ---------------

ACCEPTED, REJECTED, UNJUDGED = "accepted", "rejected", "unjudged"


@dataclass(frozen=True)
class StepCheck:
    status: str      # ACCEPTED | REJECTED | UNJUDGED
    why: str


def check_step(g: G, m: Move, h: G) -> StepCheck:
    """Is ``h`` what Dau's rule ``m`` makes of ``g``?

    ACCEPTED iff ``legal(g, m)`` holds and ``h`` is ``same_graph`` to a result
    the rule licenses, built here from ``g``. REJECTED when the move is not
    legal or the result is not a licensed one. UNJUDGED when the kernel cannot
    say: ``legal`` abstains, or nothing builds a result for the rule. An
    unjudged step is not a certified one.

    For two rules the licensed results are an unbounded family — an extension
    may add any connected network, a rearrangement any connected ligature — so
    which member is meant is read from ``h``, held to the lemma's conditions,
    and that member built from ``g`` (``SHOWN_BY_THE_RESULT``).
    """
    verdict, why = legal(g, m)
    if verdict is None:
        return StepCheck(UNJUDGED, why)
    if not verdict:
        return StepCheck(REJECTED, f"not a legal {m.rule}: {why}")
    problems: List[str] = []
    if not dominating_nodes(h):
        problems.append("the result is not an EGI (Def 12.5)")
    problems += maps_carried(g, h)
    try:
        forms, why_none = licensed(g, m, h)
    except ValueError as exc:
        return StepCheck(UNJUDGED, f"not judged: {exc}")
    if forms is None:
        return StepCheck(UNJUDGED, f"not judged: no licensed result is built for {m.rule}")
    # Every form is read by its names before any is put to the search: with
    # two licensed forms, the search would otherwise have to refute the first
    # before the second, which is the result, was looked at.
    if not (any(_same_keeping_names(f, h) for f in forms)
            or any(_isomorphic_by_search(f, h) for f in forms)):
        problems.append("the result differs from the licensed change"
                        + (f": {why_none}" if why_none else ""))
    if problems:
        return StepCheck(REJECTED, "; ".join(problems))
    return StepCheck(ACCEPTED, why)
