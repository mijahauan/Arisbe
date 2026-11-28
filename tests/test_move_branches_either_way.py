"""Moving a branch along a ligature, from either vertex — worked cases.

The hand-built complement to the enumerated calculus suite for the conformance
arc's Phase 3, item 10. Dau Lemma 16.1 (p.169-171): "Let va, vb be two
vertices with c := ctx(va) = ctx(vb) and vaΘvb, and let e be an edge such that
the hook (e, i) is attached to va. Let G' be obtained from G by replacing va
by vb on the hook (e, i). Then G and G' are syntactically equivalent." Θ is
symmetric (Def 15.1, p.163) and the move names an unordered pair, so the lemma
licenses the move when a hook on EITHER vertex qualifies.

The engine took the first vertex in its canonical order as va and asked only
whether that one carried a hook the lemma lets move. When va's every hook sat
on the join's only witness it refused, though the other vertex carried a hook
that could go — the ledger entry ``move-branches-tries-one-direction-only``,
reproduced by hand in the first test. It tries the other orientation now. The
side condition is unchanged: no hook is moved off the identity edge that alone
witnesses vaΘvb, which is the move that erased ``x = "a"`` before ``85d316c``.

Each case goes through the door, so the kernel judges what the engine did.
"""
import pytest

import tarski
from calculus_certify import Act, EngineRefusal, certify
from dau_kernel import ACCEPTED, Move, legal, same_graph
from egif_parser_dau import parse_egif


def _pair(g):
    return tuple(sorted(v.id for v in g.V))


def _move(g):
    h, certificate = certify(g, Act("ligature", "MOVE_BRANCHES", _pair(g), g.sheet))
    assert certificate.status == ACCEPTED, certificate.why
    return h


def _refused(g) -> str:
    with pytest.raises(EngineRefusal) as refusal:
        certify(g, Act("ligature", "MOVE_BRANCHES", _pair(g), g.sheet))
    return str(refusal.value)


def _equivalent(g, h) -> bool:
    relations, constants = tarski.vocabulary(g, h)
    for size in (1, 2):
        structures, _ = tarski.universe(relations, constants, size, cap=12, sample_n=64, seed=1)
        if tarski.model_set(g, structures) != tarski.model_set(h, structures):
            return False
    return True


def _identity_edges(g):
    return [e for e, name in g.rel.items() if name == "="]


# -- either vertex may be the one the hook leaves ------------------------------

def test_the_hook_moves_from_the_vertex_that_has_one_to_move():
    """The hand reproduction of ``move-branches-tries-one-direction-only``.
    The canonical order puts the name first; the only edge on it is the
    identity edge joining it to the line, so nothing may leave it. The hook of
    ``(P x)`` may leave the line for the name, and that is the move."""
    g = parse_egif('*x (= x "a") (P x)')
    assert legal(g, Move("MOVE_BRANCHES", _pair(g), g.sheet))[0] is True
    h = _move(g)
    name = next(v.id for v in h.V if v.label == "a")
    (p,) = [e for e, rel in h.rel.items() if rel == "P"]
    assert h.nu[p] == (name,)
    assert same_graph(h, parse_egif('*x (= x "a") (P "a")'))
    assert _equivalent(g, h)


def test_the_identity_edge_that_witnesses_the_join_stays_where_it_is():
    """Not the old answer to this shape: before ``85d316c`` the engine moved
    the identity edge's own hook, leaving ``(= x x)`` and no assertion that x
    is "a"."""
    g = parse_egif('*x (= x "a") (P x)')
    h = _move(g)
    (identity,) = _identity_edges(h)
    assert set(h.nu[identity]) == {v.id for v in h.V}      # still joins the two


@pytest.mark.parametrize("text", [
    '*x (= x "a") (P x)', '(P *x) (= x "a")', '*x (= x "a") (R x x)',
    '(= *x "a") (P x) (Q x)',
])
def test_the_move_is_an_equivalence(text):
    g = parse_egif(text)
    assert _equivalent(g, _move(g))


# -- what the rule did before, it does still -------------------------------------

@pytest.mark.parametrize("text, after", [
    ("*x *y (= x y) (P x)", "*x *y (= x y) (P y)"),
    ("*x *y (= x y) (P x) (Q y)", "*x *y (= x y) (P y) (Q y)"),
    ('*x (= x "a") (R x "a")', '*x (= x "a") (R x x)'),
])
def test_where_the_first_orientation_has_a_hook_it_is_still_the_one_taken(text, after):
    """Measured on the tree before this change: these are the moves the engine
    made, and trying the canonical orientation first keeps them."""
    g = parse_egif(text)
    assert same_graph(_move(g), parse_egif(after))


# -- what is still refused ----------------------------------------------------------

def test_nothing_moves_when_the_only_edge_is_the_witness():
    g = parse_egif("*x *y (= x y)")
    assert legal(g, Move("MOVE_BRANCHES", _pair(g), g.sheet))[0] is False
    assert "Lemma 16.1" in _refused(g)


def test_an_identity_under_a_cut_is_no_ligature():
    """Def 15.1, clause 3 (p.163): the identity edge must stand in the context
    of the vertex it reaches. Under a cut it asserts, and Θ fails — whichever
    vertex is asked first."""
    g = parse_egif("*x *y (P x) (Q y) ~[ (= x y) ]")
    assert legal(g, Move("MOVE_BRANCHES", _pair(g), g.sheet))[0] is False
    assert "Def 15.1" in _refused(g)


def test_two_vertices_in_two_contexts_are_refused():
    g = parse_egif("*x (P x) ~[ *y (= x y) (Q y) ]")
    assert legal(g, Move("MOVE_BRANCHES", _pair(g), g.sheet))[0] is False
    assert "same context" in _refused(g)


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
    for text in ('*x (= x "a") (P x)', '*x (= x "a") (R x x)', "*x *y (= x y) (P x) (Q y)"):
        assert _draws_and_reads_back(_move(parse_egif(text))), text
