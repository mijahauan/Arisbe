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
from dau_kernel import ACCEPTED, same_graph
from derived_rules import deiterate_joined, iterate_and_join
from eg_reader import read_drawing, reading_matches_egi
from egif_parser_dau import parse_egif
from elk_layout_engine import ELKLayoutEngine
from style_loader import load_default_style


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
    assert steps == ["SPLIT_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]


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
