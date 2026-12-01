"""Iteration copies every vertex — worked cases.

The hand-built complement to the enumerated calculus suite for the conformance
arc's Phase 3, item 3. Dau Def 15.2 (p.164) states iteration with
V′ := V×{1} ∪ V0×{2}: the copy holds a copy of every vertex of the subgraph.
Until 2026-11-26 the engine reused a vertex of the source area when the target
was deeper, and reused a vertex the selection left out always, so the copy of
``(P x)`` hung on x itself. The author ruled that form conformed (R11).

What is tested here, each case through the door so the kernel judges it:

* IT+ copies every vertex, into the same context and into a deeper one, by
  both ways in;
* the second iteration clause (p.162), a rule of its own by R2's option A;
* iteration with a link to a Θ-related vertex in the target (p.164: W_v);
* ``derived_rules.iterate_and_join``, which reaches the graph the fused move
  produced by a recorded sequence of those rules;
* the gate's correspondence clause: what the rules produce draws and re-reads.

The first test is also the hand reproduction of the ledger entry the change
retired, ``it-plus-reuses-a-selected-vertex-in-a-deeper-context``.
"""
import pytest

import calculus_certify
import dau_kernel
from calculus_certify import Act, certify
from dau_kernel import ACCEPTED, REJECTED, Move
from derived_rules import ITERATE_AND_JOIN_RULES, iterate_and_join
from egif_parser_dau import parse_egif

WAYS = ("protocol", "engine")


def _apply(g, way, rule, selection=(), target=None, links=()):
    h, certificate = certify(g, Act(way, rule, tuple(selection), target, links=tuple(links)))
    assert certificate.status == ACCEPTED, certificate.why
    return h, certificate


def _edge(g, relation):
    return next(e for e in g.nu if g.rel[e] == relation)


def _cut(g):
    return next(iter(g.Cut)).id


def _fresh(g, h):
    return ({v.id for v in h.V} - {v.id for v in g.V}, set(h.nu) - set(g.nu))


def _certificates(monkeypatch):
    seen, real = [], calculus_certify._observe

    def spy(*args, **kwargs):
        certificate = real(*args, **kwargs)
        seen.append(certificate)
        return certificate

    monkeypatch.setattr(calculus_certify, "_observe", spy)
    return seen


# -- IT+ ------------------------------------------------------------------------

@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("deeper", [True, False])
def test_iteration_copies_the_vertex_of_the_edge_it_copies(way, deeper):
    """Def 15.2 (p.164): V′ := V×{1} ∪ V0×{2}. The edge is named with its
    vertex; into the cut the engine used to hang the copy on the original."""
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    p = _edge(g, "P")
    x = g.nu[p][0]
    h, _ = _apply(g, way, "IT+", [p, x], _cut(g) if deeper else g.sheet)
    vertices, edges = _fresh(g, h)
    (copy,) = vertices
    (copied_edge,) = edges
    assert h.nu[copied_edge] == (copy,) and h.rel[copied_edge] == "P"
    assert dau_kernel.same_graph(
        h, parse_egif("(P *x) ~[ (Q *y) (P *z) ]" if deeper else "(P *x) (P *z) ~[ (Q *y) ]"))


@pytest.mark.parametrize("way", WAYS)
def test_a_vertex_the_selection_leaves_out_is_copied_too(way):
    """The subgraph an edge generates holds the edge's vertices (Def 12.10,
    p.132), named or not. x has a second edge, so the protocol's closure does
    not add it to the selection, and the copy used to reuse it."""
    g = parse_egif("(P *x) (R x) ~[ ]")
    h, _ = _apply(g, way, "IT+", [_edge(g, "P")], _cut(g))
    assert dau_kernel.same_graph(h, parse_egif("(P *x) (R x) ~[ (P *z) ]"))


@pytest.mark.parametrize("way", WAYS)
def test_a_constant_is_copied_as_a_vertex_of_the_same_name(way):
    g = parse_egif('(P "a") ~[ ]')
    h, _ = _apply(g, way, "IT+", [_edge(g, "P")], _cut(g))
    assert sorted(v.label for v in h.V) == ["a", "a"]
    assert len(_fresh(g, h)[0]) == 1


@pytest.mark.parametrize("way", WAYS)
def test_an_isolated_vertex_named_alone_is_copied(way):
    """A vertex alone is a subgraph (Def 12.10). Into a deeper context the
    engine used to report success and insert nothing."""
    g = parse_egif("[*x] ~[ ]")
    (x,) = (v.id for v in g.V)
    h, _ = _apply(g, way, "IT+", [x], _cut(g))
    (copy,), edges = _fresh(g, h)
    assert not edges and h.get_context(copy) == _cut(g)


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("deeper", [True, False])
@pytest.mark.parametrize("text", ['(P *x) ~[ ]', '(P *x) (R x *y) ~[ ]',
                                  '(P *x) ~[ ] ~[ (S x) ]'])
def test_a_vertex_named_without_its_edges_is_copied_as_a_vertex(way, deeper, text):
    """Dau's iteration copies a subgraph that need not be closed (Def 15.2,
    p.162-164; Def 12.10, p.132), so a vertex named alone is iterated as a
    vertex. Until 2026-11-26 the protocol closed the selection over the
    vertex's edges first and copied the closure — the ledger's
    ``it-plus-auto-closes-a-vertex-selection``, of which this is the hand
    reproduction. The engine's own way already copied the vertex alone; the
    two ways agree now (the author's ruling R12)."""
    g = parse_egif(text)
    x = g.nu[_edge(g, "P")][0]
    target = next(c.id for c in g.Cut if not g.area[c.id]) if deeper else g.sheet
    h, _ = _apply(g, way, "IT+", [x], target)
    (copy,), edges = _fresh(g, h)
    assert not edges and h.get_context(copy) == target
    assert len(h.nu) == len(g.nu)                    # no edge came with it


@pytest.mark.parametrize("way", WAYS)
def test_an_edge_on_a_quoting_name_is_not_iterated_and_its_neighbour_is(way):
    """The quotation guard judges what will be COPIED. An edge brings the
    vertices it reaches, so an edge on a quoting name, named alone, would copy
    the name — a second proposition-sorted vertex with no oval. From Phase 3
    item 3 until this was found (2026-11-26, in item 4) the engine's own way
    did that; the protocol refused only because it widened the selection to
    the name first. Both refuse now. The plain vertex beside the name is no
    part of the apparatus and is copied alone."""
    from egi_core_dau import Edge, Vertex
    from quotation_overlay import scribe_quotation

    g, _mark, oval = scribe_quotation(parse_egif(""), "claim", parse_egif("(bird *x)"))
    name = g.quotation[oval]
    g = g.with_vertex_in_context(Vertex("speaker"), g.sheet)
    g = g.with_edge(Edge("says"), ("speaker", name), "asserted", g.sheet)

    with pytest.raises(AssertionError) as refusal:
        certify(g, Act(way, "IT+", ("says",), g.sheet))
    assert "Quoting name" in str(refusal.value)

    h, certificate = certify(g, Act(way, "IT+", ("speaker",), g.sheet))
    (copy,), edges = _fresh(g, h)
    assert not edges and h.sort == g.sort and h.quotation == g.quotation
    assert certificate.status == dau_kernel.UNJUDGED      # the kernel abstains here


def test_the_closure_of_an_iterated_vertex_is_offered_not_taken():
    """R3 for IT+: the closed subgraph the selection generates is a proposal
    on a VALID step, an alternative to the move named. Naming it copies it."""
    from rule_interaction import advance_interaction, begin_interaction

    g = parse_egif('(P *x) (R x *y) ~[ ]')
    x = g.nu[_edge(g, "P")][0]
    step = advance_interaction(begin_interaction("IT+", g), [x])
    assert step.valid and step.data["selection"] == frozenset({x})
    assert step.expanded_selection is None
    assert step.proposed_selection == frozenset({x, *g.nu}) | {g.nu[_edge(g, "R")][1]}

    for way in WAYS:
        h, _ = _apply(g, way, "IT+", sorted(step.proposed_selection), _cut(g))
        vertices, edges = _fresh(g, h)
        assert len(vertices) == 2 and len(edges) == 2

    # An edge brings its vertices into the copy named or not, so there is
    # nothing to offer when the edges are what is named.
    step = advance_interaction(begin_interaction("IT+", g), sorted(g.nu))
    assert step.valid and step.proposed_selection is None


@pytest.mark.parametrize("way", WAYS)
def test_a_line_a_copied_cut_reaches_is_copied_with_the_cut(way):
    """The cut's edge is in the subgraph (Def 12.10: area′(c′) = area(c′)), so
    its vertex beside the cut is too."""
    g = parse_egif("*x ~[ (P x) ] ~[ ]")
    full = next(c.id for c in g.Cut if g.area[c.id])
    empty = next(c.id for c in g.Cut if not g.area[c.id])
    h, _ = _apply(g, way, "IT+", [full], empty)
    assert dau_kernel.same_graph(h, parse_egif("*x ~[ (P x) ] ~[ *z ~[ (P z) ] ]"))


@pytest.mark.parametrize("way", WAYS)
def test_an_edge_on_a_vertex_in_an_enclosing_context_is_not_iterated(way):
    """R21 (2026-11-29). An edge hooked to a vertex ABOVE its own context is
    in no subgraph of that context (Def 12.10, p.132), so one iteration does
    not take it. Until the ruling both ways copied it onto the same outer
    vertex — Arisbe's reading, named as such. The derived rule reaches that
    graph by adding a vertex to the ligature (Def 12.14, p.137); its worked
    cases are ``test_outer_line_by_expansion.py``'s."""
    g = parse_egif("*x ~[ (P x) ~[ ] ]")
    inner = next(c.id for c in g.Cut if g.get_context(c.id) != g.sheet)
    with pytest.raises(AssertionError) as refusal:          # EngineRefusal is one
        certify(g, Act(way, "IT+", (_edge(g, "P"),), inner))
    assert "ITERATE_AND_JOIN" in str(refusal.value)
    h, derivation = iterate_and_join(g, [_edge(g, "P")], inner)
    assert not _fresh(g, h)[0]
    assert dau_kernel.same_graph(h, parse_egif("*x ~[ (P x) ~[ (P x) ] ]"))
    assert derivation.count("IT+") == 1 and "SPLIT_VERTEX" in derivation


def test_the_kernel_no_longer_accepts_a_reused_vertex_as_one_step():
    """R11. The graph the fused move produced, offered as a single IT+."""
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    p = _edge(g, "P")
    reused = parse_egif("(P *x) ~[ (Q *y) (P x) ]")
    for selection in ((p,), (p, g.nu[p][0])):
        assert dau_kernel.check_step(g, Move("IT+", selection, _cut(g)), reused).status == REJECTED


# -- the second iteration clause --------------------------------------------------

def test_the_second_clause_carries_a_line_into_a_cut():
    """p.162: "a new vertex w and an identity edge between v and w may be
    inserted into c"."""
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    x = g.nu[_edge(g, "P")][0]
    h, certificate = _apply(g, "engine", "ITERATE_VERTEX", [x], _cut(g))
    (w,), (link,) = _fresh(g, h)
    assert certificate.steps[0].rule == "ITERATE_VERTEX"
    assert h.rel[link] == "=" and set(h.nu[link]) == {x, w}
    assert h.get_context(w) == h.get_context(link) == _cut(g)
    assert dau_kernel.theta(h, w, x)
    assert next(v for v in h.V if v.id == w).is_generic


def test_the_second_clause_works_from_inside_the_vertex_s_own_cut():
    """c ≤ ctx(v) includes ctx(v) itself, where that is a cut."""
    g = parse_egif("~[ (P *x) ]")
    (x,) = (v.id for v in g.V)
    h, _ = _apply(g, "engine", "ITERATE_VERTEX", [x], _cut(g))
    assert len(h.V) == 2


@pytest.mark.parametrize("case", ["sheet", "outward", "edge"])
def test_the_second_clause_s_refusals(case):
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    x = g.nu[_edge(g, "P")][0]
    y = g.nu[_edge(g, "Q")][0]
    selection, target = {
        "sheet": ((x,), g.sheet),            # the sheet is no cut
        "outward": ((y,), g.sheet),
        "edge": ((_edge(g, "P"),), _cut(g)),  # names no vertex
    }[case]
    assert dau_kernel.legal(g, Move("ITERATE_VERTEX", selection, target))[0] is False
    with pytest.raises(AssertionError):
        certify(g, Act("engine", "ITERATE_VERTEX", selection, target))


def test_a_merge_undoes_the_second_clause():
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    x = g.nu[_edge(g, "P")][0]
    h, _ = _apply(g, "engine", "ITERATE_VERTEX", [x], _cut(g))
    (w,), (link,) = _fresh(g, h)
    back, _ = _apply(h, "merge-checked", "MERGE_VERTICES", [x, w, link])
    assert dau_kernel.same_graph(back, g)


# -- iteration with a link --------------------------------------------------------

def test_a_copy_may_be_linked_to_its_original_in_the_same_context():
    """p.164: W_v ⊆ V with wΘv and w ∈ area(c). Θ is reflexive (p.161), so in
    the selection's own context v itself qualifies."""
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    p = _edge(g, "P")
    x = g.nu[p][0]
    h, certificate = _apply(g, "engine", "IT+", [p], g.sheet, links=[(x, x)])
    assert certificate.steps[0].links == ((x, x),)
    (copy,), edges = _fresh(g, h)
    (link,) = (e for e in edges if h.rel[e] == "=")
    assert h.nu[link] == (copy, x) and h.get_context(link) == g.sheet      # ((v, 2), (w, 1)), p.164


def test_a_link_to_a_vertex_that_is_not_theta_related_is_refused():
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    p = _edge(g, "P")
    x, y = g.nu[p][0], g.nu[_edge(g, "Q")][0]
    assert dau_kernel.legal(g, Move("IT+", (p,), _cut(g), links=((x, y),)))[0] is False
    with pytest.raises(AssertionError, match="Θ-related"):
        certify(g, Act("engine", "IT+", (p,), _cut(g), links=((x, y),)))


def test_a_link_must_end_in_the_target_and_start_in_the_subgraph():
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    p = _edge(g, "P")
    x, y = g.nu[p][0], g.nu[_edge(g, "Q")][0]
    for links in (((x, x),), ((y, y),)):     # x is not in the cut; y is not in the subgraph
        assert dau_kernel.legal(g, Move("IT+", (p,), _cut(g), links=links))[0] is False
        with pytest.raises(AssertionError):
            certify(g, Act("engine", "IT+", (p,), _cut(g), links=links))


# -- the derived rule ---------------------------------------------------------------

@pytest.mark.parametrize("text, relation, deeper, result, rules", [
    ("(P *x) ~[ (Q *y) ]", "P", True, "(P *x) ~[ (Q *y) (P x) ]",
     ["ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]),
    # The link runs from the copy (p.164) and a merge erases the vertex at its
    # edge's second end (p.174), so beside its original the copy is merged
    # back after a turn (R27, 2026-11-30).
    ("(P *x) ~[ (Q *y) ]", "P", False, "(P *x) (P x) ~[ (Q *y) ]",
     ["IT+", "ORIENT_IDENTITY", "MERGE_VERTICES"]),
    ('(P "a") ~[ (Q *y) ]', "P", True, '(P "a") ~[ (Q *y) (P "a") ]',
     ["ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]),
    ('(R *x "a") ~[ ]', "R", True, '(R *x "a") ~[ (R x "a") ]',
     ["ITERATE_VERTEX"] * 2 + ["IT+"] + ["MERGE_VERTICES"] * 4),
])
def test_iterate_and_join_reaches_the_fused_result_by_recorded_rules(
        monkeypatch, text, relation, deeper, result, rules):
    g = parse_egif(text)
    seen = _certificates(monkeypatch)
    h, derivation = iterate_and_join(g, [_edge(g, relation)], _cut(g) if deeper else g.sheet)
    assert derivation == rules and set(rules) <= ITERATE_AND_JOIN_RULES
    assert [c.steps[0].rule for c in seen] == rules
    assert all(c.status == ACCEPTED for c in seen), [c.why for c in seen]
    assert len(h.V) == len(g.V)                         # every line joined back
    assert {v.id for v in h.V} == {v.id for v in g.V}   # and the originals survive
    expected = parse_egif(result)
    assert (len(h.E), len(h.Cut)) == (len(expected.E), len(expected.Cut))
    assert _one_line_per_original(g, h, relation)


def _one_line_per_original(g, h, relation) -> bool:
    """Each copy of the relation hangs on exactly the vertices the original does."""
    original = _edge(g, relation)
    return all(h.nu[e] == g.nu[original] for e in h.nu if h.rel[e] == relation)


def test_iterate_and_join_of_a_closed_cut_is_one_iteration(monkeypatch):
    g = parse_egif("~[ (A *z) ] ~[ ]")
    full = next(c.id for c in g.Cut if g.area[c.id])
    empty = next(c.id for c in g.Cut if not g.area[c.id])
    seen = _certificates(monkeypatch)
    h, derivation = iterate_and_join(g, [full], empty)
    assert derivation == ["IT+"] and [c.status for c in seen] == [ACCEPTED]
    assert dau_kernel.same_graph(h, parse_egif("~[ (A *z) ] ~[ ~[ (A *w) ] ]"))


def test_iterate_and_join_may_join_some_lines_and_leave_others_copied():
    g = parse_egif("(R *x *y) ~[ ]")
    r = _edge(g, "R")
    x, y = g.nu[r]
    h, derivation = iterate_and_join(g, [r], _cut(g), joins=[x])
    assert derivation == ["ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]
    (copy,) = _fresh(g, h)[0]
    (copied_edge,) = (e for e in h.nu if h.rel[e] == "R" and e != r)
    assert h.nu[copied_edge] == (x, copy)
    with pytest.raises(ValueError):
        iterate_and_join(g, [r], _cut(g), joins=["nobody"])


def test_universal_instantiation_keeps_a_line_standing_beside_the_universal():
    """The interaction the specification asked to be checked (§4.1): the
    universal's own line is copied fresh and joined once; a constant on the
    sheet that the universal's ink reaches is copied by iteration and joined
    back, so it stays one line and the instantiation does not join twice.

    The target is the inner area of a double cut, a positive one. Until
    2026-11-28 this test instantiated into a single empty cut: the copy's own
    area was then positive, and the join an identity edge scribed there by no
    rule — the departure itself, which is why the test passed. That case is
    now refused (``test_certify_departures``)."""
    from derived_rules import universal_instantiation

    g = parse_egif('(K "a") (M "s") ~[ (M *x) ~[ (R x "a") ] ] ~[ ~[ ] ]')
    universal = next(c.id for c in g.Cut if g.get_context(c.id) == g.sheet
                     and any(x in g.nu for x in g.area[c.id]))
    target = next(c.id for c in g.Cut if not g.area[c.id])
    s = next(v.id for v in g.V if v.label == "s")
    h = universal_instantiation(g, universal_cut=universal, target_area=target, join_vertex=s)
    assert sorted(v.label for v in h.V if not v.is_generic) == ["a", "s"]
    assert dau_kernel.same_graph(h, parse_egif(
        '(K "a") (M "s") ~[ (M *x) ~[ (R x "a") ] ] ~[ ~[ ~[ (M "s") ~[ (R "s" "a") ] ] ] ]'))


# -- the gate's correspondence clause -------------------------------------------------

def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


@pytest.mark.parametrize("text, relation", [
    ("(P *x) ~[ (Q *y) ]", "P"), ('(R *x "a") ~[ (S x) ]', "R"), ("(P *x) (R x) ~[ ]", "P")])
def test_what_the_three_rules_produce_draws_and_reads_back(text, relation):
    g = parse_egif(text)
    edge, cut = _edge(g, relation), _cut(g)
    x = g.nu[edge][0]
    copied, _ = _apply(g, "protocol", "IT+", [edge], cut)
    extended, _ = _apply(g, "engine", "ITERATE_VERTEX", [x], cut)
    (w,) = _fresh(g, extended)[0]
    linked, _ = _apply(extended, "engine", "IT+", [edge], cut, links=[(x, w)])
    joined, _ = iterate_and_join(g, [edge], cut)
    for state in (copied, extended, linked, joined):
        assert _draws_and_reads_back(state), text
