"""Inserting an edge onto vertices already there — worked cases.

The hand-built complement to the enumerated calculus suite for the conformance
arc's Phase 3, item 9. Dau Def 15.2 (p.163) defines erasing an edge e from
ctx(e) with V^(e) := V — the edge goes, every vertex stays — and says "G is
derived from G^(e) by inserting the edge e into the context c"; the rule
(p.163) allows it when c is negative. So in a negative context an edge may be
inserted onto vertices that are already in the graph: ``*x ~[ ]`` becomes
``*x ~[ (P x) ]``.

Until 2026-11-27 the engine had no way to do it. Insertion took standalone
EGIF only, and ``(P x)`` names a line that content cannot see ("Undefined
variable x") — the ledger entry ``ins-edge-has-no-entry-point``, reproduced by
hand in the first test. ``INS_EDGE`` takes the relation's name and the
vertices the edge hooks, in argument order.

Each case goes through the door, so the kernel judges what the engine did.
"""
import pytest

import dau_kernel
import tarski
from calculus_certify import Act, EngineRefusal, certify, name_move
from dau_kernel import ACCEPTED, REJECTED, Move, check_step, legal, same_graph
from egi_core_dau import Edge
from egif_parser_dau import parse_egif


def _insert(g, relation, vertices, area):
    h, certificate = certify(g, Act("engine", "INS_EDGE", tuple(vertices), area, relation))
    assert certificate.status == ACCEPTED, certificate.why
    assert [step.rule for step in certificate.steps] == ["INS_EDGE"]
    return h


def _refused(g, relation, vertices, area) -> str:
    with pytest.raises(EngineRefusal) as refusal:
        certify(g, Act("engine", "INS_EDGE", tuple(vertices), area, relation))
    return str(refusal.value)


def _line(g, name):
    """The vertex EGIF wrote as ``*name``."""
    return next(v for v, label in g.variable_names.items() if label == name)


def _cut(g, depth=1):
    def level(c):
        n, area = 0, c
        while area != g.sheet:
            area, n = g.get_context(area), n + 1
        return n
    return next(c.id for c in g.Cut if level(c.id) == depth)


def _new_edge(g, h):
    (edge,) = set(h.nu) - set(g.nu)
    return edge


# -- an edge onto vertices already there (Def 15.2, p.163) ----------------------

def test_an_edge_is_inserted_onto_a_line_that_stands_outside_the_cut():
    """The hand reproduction of ``ins-edge-has-no-entry-point``: legal by the
    kernel, and refused until 2026-11-27 because nothing could perform it."""
    g = parse_egif("*x ~[ ]")
    x, cut = _line(g, "x"), _cut(g)
    assert legal(g, Move("INS_EDGE", (x,), cut, "P"))[0] is True
    h = _insert(g, "P", [x], cut)
    assert same_graph(h, parse_egif("*x ~[ (P x) ]"))
    assert len(h.V) == len(g.V)                      # V^(e) := V, read backwards
    edge = _new_edge(g, h)
    assert h.get_context(edge) == cut and h.nu[edge] == (x,)


def test_the_standalone_insertion_still_cannot_name_the_line():
    """Why the rule needed its own way in: INS reads content with no host."""
    g = parse_egif("*x ~[ ]")
    with pytest.raises(AssertionError) as refusal:
        certify(g, Act("protocol", "INS", (), _cut(g), "(P x)"))
    assert "Undefined variable x" in str(refusal.value)


def test_the_vertices_are_hooked_in_the_order_given():
    g = parse_egif("(A *x) (B *y) ~[ ]")
    x, y, cut = _line(g, "x"), _line(g, "y"), _cut(g)
    forward = _insert(g, "Loves", [x, y], cut)
    backward = _insert(g, "Loves", [y, x], cut)
    assert forward.nu[_new_edge(g, forward)] == (x, y)
    assert backward.nu[_new_edge(g, backward)] == (y, x)
    assert same_graph(forward, parse_egif("(A *x) (B *y) ~[ (Loves x y) ]"))
    assert same_graph(backward, parse_egif("(A *x) (B *y) ~[ (Loves y x) ]"))
    assert not same_graph(forward, backward)


def test_one_vertex_may_take_two_hooks():
    g = parse_egif("*x ~[ ]")
    x, cut = _line(g, "x"), _cut(g)
    h = _insert(g, "R", [x, x], cut)
    assert same_graph(h, parse_egif("*x ~[ (R x x) ]"))


def test_a_vertex_standing_in_the_target_itself_is_hooked():
    g = parse_egif("~[ [*x] ]")
    x, cut = _line(g, "x"), _cut(g)
    assert same_graph(_insert(g, "P", [x], cut), parse_egif("~[ (P *x) ]"))


def test_an_edge_is_inserted_onto_a_name():
    g = parse_egif('(Q "a") ~[ ]')
    a = next(v.id for v in g.V if v.label == "a")
    h = _insert(g, "P", [a], _cut(g))
    assert len(h.V) == 1 and sorted(h.rel.values()) == ["P", "Q"]
    assert h.nu[_new_edge(g, h)] == (a,)


def test_an_identity_edge_is_an_edge():
    g = parse_egif("*x *y ~[ ]")
    x, y, cut = _line(g, "x"), _line(g, "y"), _cut(g)
    h = _insert(g, "=", [x, y], cut)
    assert same_graph(h, parse_egif("*x *y ~[ (= x y) ]"))


def test_three_cuts_down_is_negative_again():
    g = parse_egif("*x ~[ ~[ ~[ ] ] ]")
    x, innermost = _line(g, "x"), _cut(g, 3)
    assert same_graph(_insert(g, "P", [x], innermost), parse_egif("*x ~[ ~[ ~[ (P x) ] ] ]"))


def test_inserting_the_same_edge_twice_adds_two_edges():
    g = parse_egif("*x ~[ ]")
    x, cut = _line(g, "x"), _cut(g)
    twice = _insert(_insert(g, "P", [x], cut), "P", [x], cut)
    assert same_graph(twice, parse_egif("*x ~[ (P x) (P x) ]"))


# -- one way only ----------------------------------------------------------------

def _models(g, h):
    relations, constants = tarski.vocabulary(g, h)
    for size in (1, 2):
        structures, _ = tarski.universe(relations, constants, size, cap=12, sample_n=64, seed=1)
        yield tarski.model_set(g, structures), tarski.model_set(h, structures)


def test_the_insertion_is_sound_and_is_not_an_equivalence():
    """Insertion weakens a negated area: what held still holds, and more
    structures satisfy the result."""
    g = parse_egif("(Q *x) ~[ (R x) ]")
    h = _insert(g, "P", [_line(g, "x")], _cut(g))
    pairs = list(_models(g, h))
    assert all(before <= after for before, after in pairs)
    assert any(before < after for before, after in pairs)


# -- what is refused --------------------------------------------------------------

@pytest.mark.parametrize("where", ["the sheet", "a cut inside a cut"])
def test_a_positive_context_is_refused(where):
    g = parse_egif("*x ~[ ~[ ] ]")
    area = g.sheet if where == "the sheet" else _cut(g, 2)
    x = _line(g, "x")
    assert legal(g, Move("INS_EDGE", (x,), area, "P"))[0] is False
    assert "negative" in _refused(g, "P", [x], area)


def test_a_vertex_the_target_cannot_reach_is_refused():
    """Def 12.5 (p.123): an edge's context must lie within each of its
    vertices' contexts. A line inside one cut cannot be hooked from a sibling
    cut, nor from the area around its own."""
    g = parse_egif("~[ [*x] ] ~[ ~[ [*y] ] ]")
    x, y = _line(g, "x"), _line(g, "y")
    other = next(c.id for c in g.Cut if g.get_context(c.id) == g.sheet and x not in g.area[c.id])
    for vertex, area in ((x, other), (y, other)):
        assert legal(g, Move("INS_EDGE", (vertex,), area, "P"))[0] is False
        assert "Def 12.5" in _refused(g, "P", [vertex], area)


def test_an_edge_needs_a_vertex_already_there_and_a_name():
    g = parse_egif("*x ~[ ]")
    x, cut = _line(g, "x"), _cut(g)
    assert "INS" in _refused(g, "P", [], cut)             # no vertex: that is INS's
    assert "not a vertex" in _refused(g, "P", ["nobody"], cut)
    assert "not a vertex" in _refused(g, "P", [cut], cut)
    assert "relation" in _refused(g, "", [x], cut)
    assert "does not exist" in _refused(g, "P", [x], "nowhere")


def test_a_name_keeps_its_arity():
    """Def 12.6-12.7 (p.124): a relation name has one arity and every edge
    carries it."""
    g = parse_egif("(P *x) *y ~[ ]")
    x, y, cut = _line(g, "x"), _line(g, "y"), _cut(g)
    assert legal(g, Move("INS_EDGE", (x, y), cut, "P"))[0] is False
    assert "arity" in _refused(g, "P", [x, y], cut)
    assert legal(g, Move("INS_EDGE", (x,), cut, "="))[0] is False
    assert "arity" in _refused(g, "=", [x], cut)


def test_nothing_is_inserted_into_a_quotation_or_onto_a_quoting_name():
    """B-min, Arisbe's extension: no rule works inside the oval, and the
    quoting name is not an ordinary line."""
    from test_cut_named_with_its_contents import _exhibit

    g, oval, _name, _said, _ = _exhibit()               # the oval on the sheet: depth 1
    inside = next(v.id for v in g.V if g.get_context(v.id) == oval)
    assert "quotation" in _refused(g, "P", [inside], oval).lower()
    g, _oval, name, _said, outer = _exhibit(inside_a_cut=True)
    assert "quot" in _refused(g, "P", [name], outer).lower()


# -- the kernel's side --------------------------------------------------------------

def test_the_kernel_accepts_this_result_and_no_other():
    # (A x) and (B y) tell the two lines apart, so a swap is a different graph.
    g = parse_egif("(A *x) (B *y) ~[ ~[ ~[ ] ] ]")
    x, y, cut, innermost = _line(g, "x"), _line(g, "y"), _cut(g), _cut(g, 3)
    move = Move("INS_EDGE", (x, y), cut, "Loves")
    right = g.with_edge(Edge("hand"), (x, y), "Loves", cut)
    assert check_step(g, move, right).status == ACCEPTED
    swapped = g.with_edge(Edge("hand"), (y, x), "Loves", cut)
    elsewhere = g.with_edge(Edge("hand"), (x, y), "Loves", innermost)
    renamed = g.with_edge(Edge("hand"), (x, y), "Hates", cut)
    for wrong in (swapped, elsewhere, renamed, g):
        assert check_step(g, move, wrong).status == REJECTED


def test_the_certificate_names_dau_s_rule_and_keeps_the_order():
    g = parse_egif("*x *y ~[ ]")
    x, y, cut = _line(g, "x"), _line(g, "y"), _cut(g)
    assert name_move(g, "INS_EDGE", (y, x), cut, "Loves") == Move("INS_EDGE", (y, x), cut, "Loves")


# -- the drawing keeps up (the correspondence check, §3.3) -------------------------

def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


def test_what_the_rule_produces_draws_and_reads_back():
    """The gate's correspondence clause: each new edge hangs on lines that
    cross the cut it was inserted into."""
    g = parse_egif("*x *y ~[ ~[ ~[ ] ] ]")
    x, y, cut, innermost = _line(g, "x"), _line(g, "y"), _cut(g), _cut(g, 3)
    for name, egi in [("one hook", _insert(g, "P", [x], cut)),
                      ("two lines", _insert(g, "Loves", [x, y], cut)),
                      ("one line twice", _insert(g, "R", [x, x], cut)),
                      ("three cuts down", _insert(g, "Loves", [y, x], innermost)),
                      ("an identity edge", _insert(g, "=", [x, y], cut))]:
        assert _draws_and_reads_back(egi), name
