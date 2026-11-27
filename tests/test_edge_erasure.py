"""Erasing an edge removes the edge only — worked cases.

The hand-built complement to the enumerated calculus suite for the conformance
arc's Phase 3, item 2. Dau Def 15.2 (p.165) states the edge clause of erasure
with V^(e) := V: the vertices stay, even when the edge was a vertex's last.
Until 2026-11-26 the engine's erasure closure added each vertex the erasure
would isolate and erased it too.

Each case goes through the door, so the kernel judges what the engine did, and
by both ways in that perform an erasure (the protocol and the engine).

The first test is also the hand reproduction of the ledger entry the change
retired, ``era-also-erases-the-vertex-it-isolates``; the quotation test is that
of ``era-closure-drags-a-quoting-name``.

Since Phase 3 item 4 (the same day) the file also holds the other half of what
a selection may be: a vertex named without all its edges is refused, and the
closed subgraph it generates is offered as the move to name instead (the
author's ruling R3). Those tests are the hand reproduction of
``era-auto-closes-a-vertex-selection``.
"""
import pytest

import dau_kernel
import world_scroll
from calculus_certify import Act, certify
from dau_kernel import ACCEPTED
from egi_core_dau import Edge
from egif_parser_dau import parse_egif

WAYS = ("protocol", "engine")


def _apply(g, way, rule, selection=(), target=None):
    h, certificate = certify(g, Act(way, rule, tuple(selection), target))
    assert certificate.status == ACCEPTED, certificate.why
    return h, certificate


def _edge(g, relation):
    return next(e for e in g.nu if g.rel[e] == relation)


def _ids(g):
    return {v.id for v in g.V} | {e.id for e in g.E} | {c.id for c in g.Cut}


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("text", ['(P *x)', '(P "a")', '(R *x "a")'])
def test_erasing_a_vertex_s_last_edge_leaves_the_vertex(way, text):
    """Def 15.2 (p.165): V^(e) := V."""
    g = parse_egif(text)
    edge = next(iter(g.nu))
    h, certificate = _apply(g, way, "ERA", [edge], g.sheet)
    assert _ids(g) - _ids(h) == {edge}
    assert {v.id for v in h.V} == {v.id for v in g.V}
    assert certificate.steps[0].rule == "ERA"


@pytest.mark.parametrize("way", WAYS)
def test_the_vertex_left_standing_is_erased_by_its_own_rule(way):
    """A generic vertex by the vertex rule, a constant by Existence of
    Constants; the three steps reach the blank sheet."""
    g = parse_egif('(R *x "a")')
    edge = next(iter(g.nu))
    line = next(v.id for v in g.V if v.is_generic)
    name = next(v.id for v in g.V if not v.is_generic)
    h, _ = _apply(g, way, "ERA", [edge], g.sheet)
    h, c1 = _apply(h, "engine", "VERTEX_ERA", [line])
    h, c2 = _apply(h, "engine", "CONSTANT_EXISTENCE", [name])
    assert (c1.steps[0].rule, c2.steps[0].rule) == ("VERTEX_ERA", "CONSTANT_EXISTENCE")
    assert dau_kernel.same_graph(h, parse_egif(""))


@pytest.mark.parametrize("way", WAYS)
def test_an_edge_named_with_its_vertex_goes_as_one_closed_subgraph(way):
    """Def 15.2 (p.164): a closed subgraph may be erased from a positive
    context — when the selection names it."""
    g = parse_egif('(P *x) (Q *y)')
    edge = _edge(g, "P")
    vertex = g.nu[edge][0]
    h, _ = _apply(g, way, "ERA", [edge, vertex], g.sheet)
    assert _ids(g) - _ids(h) == {edge, vertex}


@pytest.mark.parametrize("way", WAYS)
def test_a_shared_line_is_untouched_either_way(way):
    g = parse_egif('(P *x) (Q x)')
    edge = _edge(g, "P")
    h, _ = _apply(g, way, "ERA", [edge], g.sheet)
    assert _ids(g) - _ids(h) == {edge}
    assert dau_kernel.same_graph(h, parse_egif('(Q *x)'))


@pytest.mark.parametrize("way", WAYS)
def test_a_cut_still_goes_with_everything_in_it(way):
    g = parse_egif('(P *x) ~[ (Q *y) ]')
    cut = next(iter(g.Cut)).id
    h, _ = _apply(g, way, "ERA", [cut], g.sheet)
    assert dau_kernel.same_graph(h, parse_egif('(P *x)'))


@pytest.mark.parametrize("way", WAYS)
def test_an_edge_in_a_negative_context_is_still_refused(way):
    g = parse_egif('~[ (P *x) ]')
    with pytest.raises(AssertionError):     # EngineRefusal is one; the protocol raises its own
        certify(g, Act(way, "ERA", (next(iter(g.nu)),), next(iter(g.Cut)).id))


@pytest.mark.parametrize("way", WAYS)
def test_an_edge_on_a_quoting_name_is_erased_and_the_quotation_stands(way):
    """The move named touches no quotation apparatus: the edge goes, the
    quoting name and its oval stay. The closure used to add the name and the
    quotation guard then refused the whole move."""
    from quotation_overlay import scribe_quotation

    g, _mark, oval = scribe_quotation(parse_egif(""), "claim", parse_egif("(bird *x)"))
    name = g.quotation[oval]
    g = g.with_edge(Edge("says"), (name,), "asserted", g.sheet)
    h, certificate = certify(g, Act(way, "ERA", ("says",), g.sheet))
    assert certificate.status == ACCEPTED, certificate.why
    assert _ids(g) - _ids(h) == {"says"}
    assert h.quotation == g.quotation and name in {v.id for v in h.V}


# -- a vertex named without its edges: refused, the closure offered (item 4) ---

@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("text", ['(P *x)', '(P *x) (Q x)', '(R *x "a")'])
def test_a_vertex_named_without_its_edges_is_refused(way, text):
    """Def 15.2 (p.164-165) erases an edge, an isolated vertex or a closed
    subgraph; a vertex with an edge the selection leaves out is none of them
    (Def 12.10, p.134). Until 2026-11-26 the engine erased the closure instead
    — a larger move than the one named (the author's ruling R3)."""
    g = parse_egif(text)
    vertex = next(v.id for v in g.V if v.is_generic)
    with pytest.raises(AssertionError) as refusal:
        certify(g, Act(way, "ERA", (vertex,), g.sheet))
    assert "not a closed subgraph" in str(refusal.value)
    for edge in (e for e, vs in g.nu.items() if vertex in vs):
        assert edge in str(refusal.value)          # the refusal names what is missing


@pytest.mark.parametrize("text", ['(P *x)', '(P *x) (Q x)', '(R *x "a")',
                                  '(P *x) ~[ (S *y) ]'])
def test_the_closure_is_offered_and_naming_it_is_the_move(text):
    """R3: refuse, and offer the closure as an explicit proposal. The proposal
    is a selection a caller can name; named, it is accepted by the kernel."""
    from rule_interaction import advance_interaction, begin_interaction

    g = parse_egif(text)
    vertex = next(v.id for v in g.V if v.is_generic and g.get_context(v.id) == g.sheet
                  and any(v.id in vs for vs in g.nu.values()))
    step = advance_interaction(begin_interaction("ERA", g), [vertex])
    assert not step.valid
    edges = {e for e, vs in g.nu.items() if vertex in vs}
    assert step.proposed_selection == frozenset({vertex} | edges)
    for way in WAYS:
        h, _ = _apply(g, way, "ERA", sorted(step.proposed_selection), g.sheet)
        assert _ids(g) - _ids(h) == step.proposed_selection


@pytest.mark.parametrize("way", WAYS)
def test_a_closure_that_reaches_into_a_cut_is_refused_and_not_offered(way):
    """``(P *x) ~[ (Q x) ]``, x named alone. Its closure holds Q, inside the
    cut, so no single erasure takes it. The engine's way erased all three
    until 2026-11-26 and returned ``~[ ]`` — a satisfiable graph made a
    contradiction; the protocol refused it for another reason."""
    from rule_interaction import advance_interaction, begin_interaction

    g = parse_egif('(P *x) ~[ (Q x) ]')
    vertex = next(iter(g.V)).id
    with pytest.raises(AssertionError) as refusal:
        certify(g, Act(way, "ERA", (vertex,), g.sheet))
    assert "reaches into another context" in str(refusal.value)
    step = advance_interaction(begin_interaction("ERA", g), [vertex])
    assert not step.valid and step.proposed_selection is None


@pytest.mark.parametrize("way", WAYS)
def test_a_cut_brings_its_contents_and_that_is_not_an_enlargement(way):
    """Naming a cut names everything in it (Def 12.10): no refusal, even
    where a line inside the cut has its edges deeper still."""
    g = parse_egif('(P *x) ~[ (Q *y) ~[ (S y) ] ]')
    cut = next(c.id for c in g.Cut if g.get_context(c.id) == g.sheet)
    h, _ = _apply(g, way, "ERA", [cut], g.sheet)
    assert dau_kernel.same_graph(h, parse_egif('(P *x)'))


@pytest.mark.parametrize("way", WAYS)
def test_a_vertex_named_beside_a_quoting_name_is_refused_and_the_closure_offered(way):
    """The case item 2 uncovered and held for this item. A vertex whose edge
    reaches a quoting name was refused before item 2 for an unrelated reason
    (the old closure dragged the name in), then auto-closed and applied —
    twenty such moves in the exhaustive run. It is refused now for the right
    reason, and the closure it is offered leaves the quotation standing."""
    from egi_core_dau import Vertex
    from quotation_overlay import scribe_quotation
    from rule_interaction import advance_interaction, begin_interaction

    g, _mark, oval = scribe_quotation(parse_egif(""), "claim", parse_egif("(bird *x)"))
    name = g.quotation[oval]
    g = g.with_vertex_in_context(Vertex("speaker"), g.sheet)
    g = g.with_edge(Edge("says"), ("speaker", name), "asserted", g.sheet)
    with pytest.raises(AssertionError) as refusal:
        certify(g, Act(way, "ERA", ("speaker",), g.sheet))
    assert "not a closed subgraph" in str(refusal.value) and "says" in str(refusal.value)

    step = advance_interaction(begin_interaction("ERA", g), ["speaker"])
    assert step.proposed_selection == frozenset({"speaker", "says"})
    h, _ = _apply(g, way, "ERA", ["speaker", "says"], g.sheet)
    assert _ids(g) - _ids(h) == {"speaker", "says"}
    assert h.quotation == g.quotation and name in {v.id for v in h.V}


def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


@pytest.mark.parametrize("text", ['(P *x) (Q *y)', '(P "a") ~[ (Q *y) ]',
                                  '(R *x "a") ~[ (S x) ]', '~[ ~[ (P *x) (Q "a") ] ]'])
def test_the_vertex_an_erasure_leaves_draws_and_reads_back(text):
    """The gate's correspondence clause for this family: "an isolated vertex
    left by edge erasure must draw and re-read"."""
    g = parse_egif(text)
    for edge in sorted(g.nu):
        area = g.get_context(edge)
        if not dau_kernel.positive(g, area):
            continue
        h, _ = _apply(g, "protocol", "ERA", [edge], area)
        assert len(h.V) == len(g.V)
        assert _draws_and_reads_back(h), (text, g.rel[edge])


# -- retraction, the production caller that leaned on the old closure ----------

def _certificates(monkeypatch):
    import calculus_certify
    seen, real = [], calculus_certify._observe

    def spy(*args, **kwargs):
        certificate = real(*args, **kwargs)
        seen.append(certificate)
        return certificate

    monkeypatch.setattr(calculus_certify, "_observe", spy)
    return seen


def test_retracting_an_atom_erases_its_private_vertices_as_their_own_steps(monkeypatch):
    resident, _ = world_scroll.wrap_m(parse_egif('(bird "Rex") (white "Tweety")'))
    seen = _certificates(monkeypatch)
    retracted, derivation = world_scroll.retract_from_m(
        resident, relation="white", labels=["Tweety"])
    assert derivation == ["ERA", "CONSTANT_EXISTENCE"]
    assert [c.steps[0].rule for c in seen] == derivation
    assert all(c.status == ACCEPTED for c in seen), [c.why for c in seen]
    assert dau_kernel.same_graph(
        world_scroll.m_view(retracted), parse_egif('(bird "Rex")'))


def test_retraction_leaves_a_shared_individual_standing(monkeypatch):
    resident, _ = world_scroll.wrap_m(parse_egif('(bird "Rex") (white "Rex")'))
    seen = _certificates(monkeypatch)
    retracted, derivation = world_scroll.retract_from_m(
        resident, relation="white", labels=["Rex"])
    assert derivation == ["ERA"]
    assert all(c.status == ACCEPTED for c in seen)
    assert dau_kernel.same_graph(
        world_scroll.m_view(retracted), parse_egif('(bird "Rex")'))


def test_retracting_a_fact_about_a_line_uses_the_vertex_rule(monkeypatch):
    resident, _ = world_scroll.wrap_m(parse_egif('(bird "Rex") (white *x)'))
    seen = _certificates(monkeypatch)
    retracted, derivation = world_scroll.retract_from_m(resident, relation="white")
    assert derivation == ["ERA", "VERTEX_ERA"]
    assert all(c.status == ACCEPTED for c in seen)
    assert dau_kernel.same_graph(
        world_scroll.m_view(retracted), parse_egif('(bird "Rex")'))


# -- existential generalisation, the other caller that leaned on it -------------

@pytest.mark.parametrize("text, result", [
    ('(P "a")', '(P *z)'),                       # the name's last hook: the name goes too
    ('(P *x)', '(P *z)'),
    ('(P "a") (Q "a")', '(P *z) (Q "a")'),       # still held by Q: it stays
])
def test_generalising_a_line_s_last_hook_erases_the_line_as_its_own_step(
        monkeypatch, text, result):
    from derived_rules import existential_generalization

    g = parse_egif(text)
    seen = _certificates(monkeypatch)
    h = existential_generalization(g, edge_id=_edge(g, "P"), position=0, new_vertex_id="z")
    assert dau_kernel.same_graph(h, parse_egif(result))
    rules = [c.steps[0].rule for c in seen]
    assert rules[:2] == ["SPLIT_VERTEX", "ERA"]
    assert rules[2:] == ([] if "Q" in text else
                         ["CONSTANT_EXISTENCE" if '"a"' in text else "VERTEX_ERA"])
    assert all(c.status == ACCEPTED for c in seen[1:]), [c.why for c in seen]
