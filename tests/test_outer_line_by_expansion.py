"""R21 — an edge on a line from an enclosing context, iterated and deiterated
by Dau's own road: add a vertex to the ligature, iterate, remove the vertex.

The author's ruling of 2026-11-29: "Let's expand 'adding a vertex to a
ligature' to conform to Def. 12.14 and Dau's claim as recorded steps along R13
lines."

Dau's subgraph holds no edge without its vertices, each standing in the
subgraph's context or in one of its cuts (Def 12.10, p.132), so ``(P x)``
under a cut, with ``x`` on the sheet, is in no subgraph of the cut's area and
no iteration copies it as it stands. His road (§25.2, p.288): "we use the rule
'adding a vertex to a ligature' to add a new vertex w_e to ctx(e)" — Def
12.14 (p.137), which is Def 16.6's split with one hook moved (p.175) — and
then the subgraph of the edge and that vertex is iterated or deiterated.

Every graph a case expects is written out as EGIF and parsed, never taken
from the rule under test.
"""
import pytest

import calculus_certify
import correspondence_attestation
import dau_kernel
from calculus_certify import Act, certify, recording
from certificate_record import BY_REPLAY, RULE_VERSION, chain_report, legacy_record, recheck
from dau_kernel import ACCEPTED, REJECTED, Move, check_step, legal, same_graph
from derived_rules import deiterate_joined, iterate_and_join
from eg_reader import read_drawing, reading_matches_egi
from egif_parser_dau import parse_egif
from elk_layout_engine import ELKLayoutEngine
from proof_authoring import ProofChain, replay_step
from style_loader import load_default_style
from tomos_service import ChainStep, TransformationChain


def _edge(g, name):
    (e,) = [e for e in g.nu if g.rel[e] == name]
    return e


def _cut_in(g, area, *, empty):
    (c,) = [c.id for c in g.Cut if g.get_context(c.id) == area
            and bool(g.area.get(c.id)) != empty]
    return c


def _closed(g, selection):
    """Whether every edge the selection brings has all its vertices in it —
    Def 12.10's second clause."""
    whole = set(dau_kernel.expand(g, tuple(selection)))
    for e in list(whole):
        if e in g.nu:
            whole |= {v for v in g.nu[e] if g.get_context(v) == g.get_context(e)}
    return all(v in whole for e in whole if e in g.nu for v in g.nu[e])


def _iterated(text, name, expect, *, derivation):
    g = parse_egif(text)
    e = _edge(g, name)
    target = _cut_in(g, g.get_context(e), empty=True)
    with recording() as seen:
        h, steps = iterate_and_join(g, [e], target)
    assert steps == derivation
    assert same_graph(h, parse_egif(expect))
    assert all(certificate.status == ACCEPTED for certificate, _g, _h in seen)
    for certificate, before, _after in seen:
        (move,) = certificate.steps
        if move.rule == "IT+":
            assert _closed(before, move.selection), \
                "an iteration was certified whose edge hooks a vertex outside the subgraph"
    return g, h


ONE_LINE = ["SPLIT_VERTEX", "ITERATE_VERTEX", "IT+",
            "MERGE_VERTICES", "MERGE_VERTICES", "MERGE_VERTICES"]


# -- iteration -------------------------------------------------------------------

def test_an_edge_on_a_sheet_line_is_iterated_into_a_cut_by_adding_a_vertex():
    _iterated('*x ~[ (P x) ~[ ] ]', "P", '*x ~[ (P x) ~[ (P x) ] ]', derivation=ONE_LINE)


def test_the_same_one_context_further_in():
    _iterated('~[ *x ~[ (P x) ~[ ] ] ]', "P", '~[ *x ~[ (P x) ~[ (P x) ] ] ]',
              derivation=ONE_LINE)


def test_a_name_standing_outside_stays_one_line():
    _iterated('(Q "a") ~[ (P "a") ~[ ] ]', "P", '(Q "a") ~[ (P "a") ~[ (P "a") ] ]',
              derivation=ONE_LINE)


def test_two_outer_lines_each_gain_and_lose_a_vertex():
    _iterated('*x *y ~[ (R x y) ~[ ] ]', "R", '*x *y ~[ (R x y) ~[ (R x y) ] ]',
              derivation=["SPLIT_VERTEX", "SPLIT_VERTEX", "ITERATE_VERTEX", "ITERATE_VERTEX",
                          "IT+"] + ["MERGE_VERTICES"] * 6)


def test_one_line_hooked_twice_gains_one_vertex():
    _iterated('*x ~[ (R x x) ~[ ] ]', "R", '*x ~[ (R x x) ~[ (R x x) ] ]',
              derivation=ONE_LINE)


def test_an_outer_line_beside_a_line_of_the_subgraph_s_own_area():
    """y stands in the edge's own area and is joined as it always was; x is
    the outer line."""
    _iterated('*x ~[ *y (R x y) ~[ ] ]', "R", '*x ~[ *y (R x y) ~[ (R x y) ] ]',
              derivation=["SPLIT_VERTEX", "ITERATE_VERTEX", "ITERATE_VERTEX", "IT+"]
              + ["MERGE_VERTICES"] * 5)


def test_an_edge_inside_a_copied_cut_that_hooks_an_outer_line():
    g = parse_egif('*x ~[ ~[ (P x) ] ~[ ] ]')
    (outer,) = [c.id for c in g.Cut if g.get_context(c.id) == g.sheet]
    holding, target = _cut_in(g, outer, empty=False), _cut_in(g, outer, empty=True)
    with recording() as seen:
        h, steps = iterate_and_join(g, [holding], target)
    assert same_graph(h, parse_egif('*x ~[ ~[ (P x) ] ~[ ~[ (P x) ] ] ]'))
    assert steps == ONE_LINE
    assert all(certificate.status == ACCEPTED for certificate, _g, _h in seen)


def test_into_its_own_area_an_outer_line_needs_no_vertex_in_the_target():
    g = parse_egif('*x ~[ (P x) ]')
    e = _edge(g, "P")
    h, steps = iterate_and_join(g, [e], g.get_context(e))
    assert same_graph(h, parse_egif('*x ~[ (P x) (P x) ]'))
    # The turn since R27 (2026-11-30): the copy's link runs from the copy, and
    # a merge erases the vertex at its edge's second end (Def 16.6, p.174).
    assert steps == ["SPLIT_VERTEX", "IT+", "ORIENT_IDENTITY", "MERGE_VERTICES",
                     "MERGE_VERTICES"]


def test_a_subgraph_with_no_outer_line_is_iterated_as_before():
    g = parse_egif('~[ *x (P x) ~[ ] ]')
    e = _edge(g, "P")
    _h, steps = iterate_and_join(g, [e], _cut_in(g, g.get_context(e), empty=True))
    assert "SPLIT_VERTEX" not in steps


# -- deiteration -----------------------------------------------------------------

def _deiterated(text, expect, *, derivation):
    g = parse_egif(text)
    inner = max((c.id for c in g.Cut), key=lambda c: len(dau_kernel.ancestors(g, c)))
    candidate = sorted(x for x in g.area[inner] if x in g.nu)
    with recording() as seen:
        h, steps = deiterate_joined(g, candidate)
    assert steps == derivation
    assert same_graph(h, parse_egif(expect))
    assert all(certificate.status == ACCEPTED for certificate, _g, _h in seen)
    for certificate, before, _after in seen:
        (move,) = certificate.steps
        if move.rule == "IT-":
            assert _closed(before, move.selection), \
                "a deiteration was certified whose edge hooks a vertex outside the subgraph"
    return g, h


# Add a vertex for the original and the copy to hang on; then, as for a copy
# joined to its original's own line (R13), carry the line into the copy's area
# and split the copy off it; turn the link; deiterate; and merge back twice.
OUT = ["SPLIT_VERTEX", "SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-",
       "MERGE_VERTICES", "MERGE_VERTICES"]


def test_a_copy_on_a_sheet_line_is_deiterated_by_adding_a_vertex_to_each():
    _deiterated('*x ~[ (P x) ~[ (P x) ] ]', '*x ~[ (P x) ~[ ] ]', derivation=OUT)


def test_a_copy_of_a_name_standing_outside():
    _deiterated('(Q "a") ~[ (P "a") ~[ (P "a") ] ]', '(Q "a") ~[ (P "a") ~[ ] ]', derivation=OUT)


def test_a_copy_beside_its_original_both_on_an_outer_line():
    g = parse_egif('*x ~[ (P x) (P x) ]')
    one = sorted(e for e in g.nu)[0]
    with recording() as seen:
        h, steps = deiterate_joined(g, [one])
    assert steps == ["SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"]
    assert same_graph(h, parse_egif('*x ~[ (P x) ]'))
    assert all(certificate.status == ACCEPTED for certificate, _g, _h in seen)


def test_a_closed_copy_is_still_one_deiteration():
    g = parse_egif('~[ *x (P x) ~[ *y (P y) ] ]')
    inner = max((c.id for c in g.Cut), key=lambda c: len(dau_kernel.ancestors(g, c)))
    _h, steps = deiterate_joined(g, sorted(g.area[inner]))
    assert steps == ["IT-"]


def test_iterating_and_deiterating_on_an_outer_line_undo_each_other():
    g = parse_egif('*x ~[ (P x) ~[ ] ]')
    e = _edge(g, "P")
    target = _cut_in(g, g.get_context(e), empty=True)
    h, _ = iterate_and_join(g, [e], target)
    back, _ = deiterate_joined(h, sorted(x for x in h.area[target] if x in h.nu))
    assert same_graph(back, g)


# -- as one step it is no rule of Dau's ----------------------------------------------

OUTER_LINES = [
    ('*x ~[ (P x) ~[ ] ]', "P", '*x ~[ (P x) ~[ (P x) ] ]'),
    ('~[ *x ~[ (P x) ~[ ] ] ]', "P", '~[ *x ~[ (P x) ~[ (P x) ] ] ]'),
    ('(Q "a") ~[ (P "a") ~[ ] ]', "P", '(Q "a") ~[ (P "a") ~[ (P "a") ] ]'),
    ('*x *y ~[ (R x y) ~[ ] ]', "R", '*x *y ~[ (R x y) ~[ (R x y) ] ]'),
    ('*x ~[ *y (R x y) ~[ ] ]', "R", '*x ~[ *y (R x y) ~[ (R x y) ] ]'),
]


def _one_step(g, rule, selection, target, way):
    return certify(g, Act(way, rule, tuple(selection), target))


def _refused_both_ways(g, rule, selection, target) -> str:
    said = []
    for way in ("protocol", "engine"):
        with pytest.raises(AssertionError) as refusal:      # EngineRefusal is one
            _one_step(g, rule, selection, target, way)
        said.append(str(refusal.value))
    return " | ".join(said)


@pytest.mark.parametrize("text, name, fused", OUTER_LINES)
def test_an_edge_on_an_outer_line_is_in_no_subgraph_the_kernel_iterates(text, name, fused):
    """Def 12.10 (p.132): V_e′ ⊆ V′ for each edge of a subgraph, and each of
    its vertices stands in the subgraph's context or in one of its cuts. The
    graph the engine reached in one step until R21 is rejected as one IT+."""
    g = parse_egif(text)
    e = _edge(g, name)
    m = Move("IT+", (e,), _cut_in(g, g.get_context(e), empty=True))
    verdict, why = legal(g, m)
    assert verdict is False, why
    assert "Def 12.10" in why and "Def 12.14" in why
    assert check_step(g, m, parse_egif(fused)).status == REJECTED


@pytest.mark.parametrize("text, name, _fused", OUTER_LINES)
def test_neither_way_in_iterates_it_and_the_refusal_names_the_derived_rule(text, name, _fused):
    g = parse_egif(text)
    e = _edge(g, name)
    said = _refused_both_ways(g, "IT+", [e], _cut_in(g, g.get_context(e), empty=True))
    assert said.count("ITERATE_AND_JOIN") == 2 and "Def 12.14" in said


def test_nor_into_its_own_area():
    g = parse_egif('*x ~[ (P x) ]')
    e = _edge(g, "P")
    assert legal(g, Move("IT+", (e,), g.get_context(e)))[0] is False
    assert "ITERATE_AND_JOIN" in _refused_both_ways(g, "IT+", [e], g.get_context(e))


def test_nor_a_cut_holding_such_an_edge():
    """The edge stands one cut deeper than the selection's context; its vertex
    stands outside that context all the same."""
    g = parse_egif('*x ~[ ~[ (P x) ] ~[ ] ]')
    (outer,) = [c.id for c in g.Cut if g.get_context(c.id) == g.sheet]
    holding, target = _cut_in(g, outer, empty=False), _cut_in(g, outer, empty=True)
    assert legal(g, Move("IT+", (holding,), target))[0] is False
    assert "ITERATE_AND_JOIN" in _refused_both_ways(g, "IT+", [holding], target)


def test_a_vertex_in_a_cut_of_the_subgraph_is_the_subgraph_s_own():
    """``~[ *x ~[ (P x) ] ] ``: the cut holding x, named whole, brings x and
    the edge under it — Def 12.10's ctx(x) ∈ Cut′ ∪ {⊤′}."""
    g = parse_egif('~[ ~[ *x ~[ (P x) ] ] ~[ ] ]')
    (outer,) = [c.id for c in g.Cut if g.get_context(c.id) == g.sheet]
    holding, target = _cut_in(g, outer, empty=False), _cut_in(g, outer, empty=True)
    assert legal(g, Move("IT+", (holding,), target))[0] is True
    for way in ("protocol", "engine"):
        _h, certificate = _one_step(g, "IT+", [holding], target, way)
        assert certificate.status == ACCEPTED


@pytest.mark.parametrize("text", [
    '*x ~[ (P x) ~[ (P x) ] ]',
    '*x ~[ (P x) (P x) ]',
    '(Q "a") ~[ (P "a") ~[ (P "a") ] ]',
    '*x ~[ (P x) ~[ (P x) (Q x) ] ]',
])
def test_a_copy_hooked_to_an_outer_line_is_not_one_deiteration(text):
    """What one iteration inserts holds a copy of every vertex of its subgraph
    (Def 15.2, p.164), and no subgraph holds this edge without its vertex."""
    g = parse_egif(text)
    candidate = max((e for e in g.nu if g.rel[e] == "P"),
                    key=lambda e: (len(dau_kernel.ancestors(g, g.get_context(e))), e))
    verdict, why = legal(g, Move("IT-", (candidate,)))
    assert verdict is False, why
    said = []
    for way in ("protocol", "engine"):
        with pytest.raises(AssertionError) as refusal:
            _one_step(g, "IT-", [candidate],
                      g.get_context(candidate) if way == "engine" else None, way)
        said.append(str(refusal.value))
    assert all("DEITERATE_JOINED" in s for s in said), said


# -- the record ----------------------------------------------------------------------

def _empty_cut_beside(g, name):
    return _cut_in(g, g.get_context(_edge(g, name)), empty=True)


def test_the_derived_iteration_is_recorded_as_one_step_with_its_expansion():
    """``ProofChain`` takes ITERATE_AND_JOIN by name, as it takes
    DEITERATE_JOINED: one step to the reader, Dau's steps in the record, and
    the parameters ``replay_step`` makes it again from."""
    g = parse_egif("*x ~[ (P x) ~[ ] ]")
    pc = ProofChain(g)
    pc.apply("ITERATE_AND_JOIN", select=lambda s: _edge(s, "P"),
             into=lambda s: _empty_cut_beside(s, "P"))
    (step,) = pc.to_chain().steps
    assert step.rule_name == "ITERATE_AND_JOIN" and step.rule_version == RULE_VERSION
    assert step.parameters["derivation"] == ONE_LINE
    assert [move["rule"] for move in step.certificate["steps"]] == ONE_LINE
    assert recheck(step.certificate, g, pc.current)[0] == ACCEPTED
    assert same_graph(pc.current, parse_egif("*x ~[ (P x) ~[ (P x) ] ]"))
    assert same_graph(replay_step(g, step.parameters), pc.current)


def _recorded_before(rule, g, h, selection, target=None):
    """One primitive step as a chain held it before the ruling: no version, no
    certificate, and the fused graph as its result."""
    params = {"rule": rule, "selection": list(selection)}
    if target is not None:
        params["target_area"] = target
    step = ChainStep(step_id="step-1", rule_name=rule, from_state_id="s0", to_state_id="s1",
                     parameters=params, timestamp="2026-11-01T00:00:00+00:00")
    return step, TransformationChain("s0", [step], {"s0": g, "s1": h})


def test_an_iteration_recorded_before_the_ruling_stands_by_the_derived_rule():
    """R5's legacy expansion, as R13's: the old single IT+ is refused for the
    outer line and for nothing else, so it is replayed by adding a vertex to
    the ligature, and the record says what it was expanded from."""
    g = parse_egif("*x ~[ (P x) ~[ ] ]")
    fused = parse_egif("*x ~[ (P x) ~[ (P x) ] ]")
    step, chain = _recorded_before("IT+", g, fused, [_edge(g, "P")], _empty_cut_beside(g, "P"))
    record, why = legacy_record(step, g, fused)
    assert record is not None, why
    assert record["expanded_from"] == "IT+" and record["status"] == ACCEPTED
    assert [move["rule"] for move in record["steps"]] == ONE_LINE
    (report,) = chain_report(chain)
    assert report.standing == BY_REPLAY
    assert same_graph(replay_step(g, step.parameters), fused)


def test_so_does_a_deiteration_recorded_before_it():
    g = parse_egif("*x ~[ (P x) ~[ (P x) (Q x) ] ]")
    left = parse_egif("*x ~[ (P x) ~[ (Q x) ] ]")
    copy = max((e for e in g.nu if g.rel[e] == "P"),
               key=lambda e: len(dau_kernel.ancestors(g, g.get_context(e))))
    step, chain = _recorded_before("IT-", g, left, [copy])
    record, why = legacy_record(step, g, left)
    assert record is not None, why
    assert record["expanded_from"] == "IT-" and record["status"] == ACCEPTED
    assert [move["rule"] for move in record["steps"]].count("IT-") == 1
    (report,) = chain_report(chain)
    assert report.standing == BY_REPLAY
    assert same_graph(replay_step(g, step.parameters), left)


def test_an_old_step_refused_for_another_reason_is_not_expanded():
    """The expansion answers one refusal. An old IT+ whose target does not lie
    inside its source's context is refused as it always was, and an old IT+
    on an outer line whose stored result is another graph is not vouched for."""
    g = parse_egif("*x ~[ (P x) ~[ ] ] ~[ ]")
    elsewhere = _cut_in(g, g.sheet, empty=True)
    step, _chain = _recorded_before("IT+", g, g, [_edge(g, "P")], elsewhere)
    record, why = legacy_record(step, g, g)
    assert record is None and "did not go through" in why
    with pytest.raises(Exception):
        replay_step(g, step.parameters)

    g = parse_egif("*x ~[ (P x) ~[ ] ]")
    step, _chain = _recorded_before("IT+", g, g, [_edge(g, "P")], _empty_cut_beside(g, "P"))
    record, why = legacy_record(step, g, g)
    assert record is None and "does not reproduce" in why


# -- the gate's correspondence clause ----------------------------------------------

@pytest.mark.parametrize("text, name", [
    ('*x ~[ (P x) ~[ ] ]', "P"),
    ('(Q "a") ~[ (P "a") ~[ ] ]', "P"),
    ('*x *y ~[ (R x y) ~[ ] ]', "R"),
])
def test_every_state_the_expansion_passes_through_is_drawn_and_read_back(text, name):
    g = parse_egif(text)
    e = _edge(g, name)
    with recording() as seen:
        iterate_and_join(g, [e], _cut_in(g, g.get_context(e), empty=True))
    engine = ELKLayoutEngine()
    for _certificate, _before, state in seen:
        dto = engine.generate_layout(state, load_default_style())
        correspondence_attestation.attest_correspondence(state, dto)
        assert reading_matches_egi(read_drawing(dto), state, ordered=False)
