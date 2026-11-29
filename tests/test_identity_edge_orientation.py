"""Turning an identity edge round, and the way iteration's link runs — worked cases.

Dau's book came to this project in two versions without anyone knowing: the
code was written to the one dated 13 September 2006, and his own site carries
the one of 23 January 2008. They differ in substance at one place the calculus
implements. The identity edge an iteration adds between the copy of v and a
vertex w already in the target runs

    2006 (p.166):  ν′(e_{v,w}) = ((w, 1), (v, 2))      from w to the copy
    2008 (p.164):  ν′(e_{v,w}) = ((v, 2), (w, 1))      from the copy to w

The author ruled on 2026-11-29 that the 2008 version governs and that the link
is conformed to it strictly, not licensed both ways (R18, R20). Strictness has
a price and Dau names the coin: Def 16.6's split scribes ν(e′) = (v, v′), old
vertex to new, which was 2006's link and is the reverse of 2008's — so a
joined copy is no longer split-then-deiterated but split, turned, deiterated.
The turn is Def 12.14 (p.137), "changing the orientation of an identity-edge":

    "Let e ∈ E^id be an identity-edge with ν(e) = (v1, v2). Let G′ := … with
    ν′(f) = ν(f) for f ≠ e, and ν′(e) = (v2, v1)."

It is one of Dau's transformation rules for ligatures, a step of the calculus
like any other (p.165: a derivation applies "one of the rules of the calculus
(Def. 15.2) or one of the transformation rules for ligatures (Def. 12.14)"),
and until this day nothing performed it: ORIENT_IDENTITY.

Each case goes through the door, so the kernel judges what the engine did.
"""
import pytest
from frozendict import frozendict

import dau_kernel
import derived_rules
import tarski
from act_classes import act_class
from calculus_certify import Act, EngineRefusal, certify, recording
from certificate_record import from_recording, recheck
from dau_kernel import ACCEPTED, REJECTED, Move, check_step, legal, same_graph
from egi_core_dau import RelationalGraphWithCuts
from egif_parser_dau import parse_egif


def _edges(g, relation):
    return sorted(e for e in g.nu if g.rel[e] == relation)


def _turn(g, edge):
    h, certificate = certify(g, Act("engine", "ORIENT_IDENTITY", (edge,)))
    assert certificate.status == ACCEPTED, certificate.why
    assert [step.rule for step in certificate.steps] == ["ORIENT_IDENTITY"]
    return h


def _with_nu(g, nu):
    return RelationalGraphWithCuts(V=g.V, E=g.E, nu=frozendict(nu), sheet=g.sheet, Cut=g.Cut,
                                   area=g.area, rel=g.rel)


def _equivalent(g, h) -> bool:
    relations, constants = tarski.vocabulary(g, h)
    for size in (1, 2, 3):
        structures, _ = tarski.universe(relations, constants, size, cap=4096, sample_n=64, seed=1)
        if tarski.model_set(g, structures) != tarski.model_set(h, structures):
            return False
    return True


# -- the rule (Def 12.14, p.137) -------------------------------------------------

def test_an_identity_edge_is_turned_round():
    g = parse_egif("*x *y (= x y) (P x)")
    (e,) = _edges(g, "=")
    h = _turn(g, e)
    assert h.nu[e] == g.nu[e][::-1]
    assert {f: s for f, s in h.nu.items() if f != e} == {f: s for f, s in g.nu.items() if f != e}
    assert (h.V, h.E, h.Cut, h.area, h.rel) == (g.V, g.E, g.Cut, g.area, g.rel)


def test_turning_it_twice_gives_the_graph_back():
    g = parse_egif("*x *y (= x y) (P x)")
    (e,) = _edges(g, "=")
    assert _turn(_turn(g, e), e).nu == g.nu


@pytest.mark.parametrize("text", [
    "*x *y (= x y) (P x) (Q y)",
    "*x (P x) ~[ *y (= x y) (Q y) ]",          # the edge under a cut, one end outside
    '*x (= x "a") ~[ (P x) ]',
])
def test_the_turn_is_an_equivalence_in_any_context(text):
    g = parse_egif(text)
    (e,) = _edges(g, "=")
    assert _equivalent(g, _turn(g, e))


def test_only_an_identity_edge_is_turned():
    g = parse_egif("*x *y (= x y) (R x y) (P x)")
    for not_an_identity_edge in (_edges(g, "R")[0], _edges(g, "P")[0], g.nu[_edges(g, "=")[0]][0]):
        assert legal(g, Move("ORIENT_IDENTITY", (not_an_identity_edge,)))[0] is False
        with pytest.raises(EngineRefusal):
            certify(g, Act("engine", "ORIENT_IDENTITY", (not_an_identity_edge,)))
    assert legal(g, Move("ORIENT_IDENTITY", tuple(_edges(g, "=") + _edges(g, "R"))))[0] is False


def test_a_loop_turned_is_the_graph_it_was():
    """ν(e) = (v, v) turned is (v, v). The rule has no clause against it."""
    g = parse_egif("*x (= x x)")
    (e,) = _edges(g, "=")
    assert _turn(g, e).nu == g.nu


def test_the_kernel_accepts_the_turned_edge_and_no_other_result():
    g = parse_egif("*x *y *z (= x y) (= y z)")
    first, second = _edges(g, "=")
    move = Move("ORIENT_IDENTITY", (first,))
    turned = _with_nu(g, {**g.nu, first: g.nu[first][::-1]})
    other_edge_turned = _with_nu(g, {**g.nu, second: g.nu[second][::-1]})
    assert check_step(g, move, turned).status == ACCEPTED
    assert check_step(g, move, g).status == REJECTED               # nothing turned
    assert check_step(g, move, other_edge_turned).status == REJECTED


def test_nothing_of_a_quotation_is_turned():
    g = parse_egif("[*z] ~[ *x *y (= x y) ]")
    (e,) = _edges(g, "=")
    name = next(v.id for v in g.V if v.id not in g.nu[e])
    g = g.with_quotation_binding(name, next(iter(g.Cut)).id, sort_name="proposition")
    assert legal(g, Move("ORIENT_IDENTITY", (e,)))[0] is None       # not Dau's: unjudged
    with pytest.raises(EngineRefusal):
        certify(g, Act("engine", "ORIENT_IDENTITY", (e,)))


def test_the_rule_is_judged_and_is_a_primitive_inference():
    assert dau_kernel.RULES["ORIENT_IDENTITY"].judged
    assert "ORIENT_IDENTITY" in dau_kernel.LICENSED
    assert act_class("ORIENT_IDENTITY") == act_class("DC+")


# -- iteration's link (Def 15.2, p.164) ------------------------------------------

def _iterated_with_a_link():
    """``*x (P x) (Q x)`` with ``(P x)`` iterated beside itself, its copy of x
    linked to x (Θ is reflexive, p.161). ``(Q x)`` is there to tell the line
    from its copy: on ``*x (P x)`` alone the two are one shape, and a link
    scribed either way gives the same graph."""
    g = parse_egif("*x (P x) (Q x)")
    (p,) = _edges(g, "P")
    (x,) = [v.id for v in g.V]
    h, certificate = certify(g, Act("engine", "IT+", (p,), g.sheet, links=((x, x),)))
    assert certificate.status == ACCEPTED, certificate.why
    (link,) = _edges(h, "=")
    (copy,) = [v.id for v in h.V if v.id != x]
    return g, h, x, p, copy, link


def test_where_copy_and_original_are_one_shape_the_link_s_way_cannot_be_told():
    """``*x (P x)`` iterated beside itself: the graph with the link scribed
    (x′, x) and the graph with it scribed (x, x′) are isomorphic."""
    g = parse_egif("*x (P x)")
    (p,) = _edges(g, "P")
    (x,) = [v.id for v in g.V]
    h, _ = certify(g, Act("engine", "IT+", (p,), g.sheet, links=((x, x),)))
    (link,) = _edges(h, "=")
    assert same_graph(h, _with_nu(h, {**h.nu, link: h.nu[link][::-1]}))


def test_iteration_s_link_runs_from_the_copy_to_the_vertex_already_there():
    """ν′(e_{v,w}) = ((v, 2), (w, 1))."""
    _g, h, x, _p, copy, link = _iterated_with_a_link()
    assert h.nu[link] == (copy, x)


def test_the_link_run_the_other_way_is_not_what_one_iteration_makes():
    g, h, x, p, copy, link = _iterated_with_a_link()
    as_2006_had_it = _with_nu(h, {**h.nu, link: (x, copy)})
    move = Move("IT+", (p,), g.sheet, links=((x, x),))
    assert check_step(g, move, h).status == ACCEPTED
    assert check_step(g, move, as_2006_had_it).status == REJECTED


def test_a_linked_copy_is_deiterated_and_one_whose_link_is_turned_is_not():
    g, h, x, _p, copy, link = _iterated_with_a_link()
    candidate = tuple(sorted({copy, link} | {e for e in h.nu if copy in h.nu[e]}))
    back, certificate = certify(h, Act("engine", "IT-", candidate, h.sheet))
    assert certificate.status == ACCEPTED and same_graph(back, g)

    turned = _turn(h, link)                                   # now (x, copy): 2006's link
    assert legal(turned, Move("IT-", candidate))[0] is False
    with pytest.raises(EngineRefusal):
        certify(turned, Act("engine", "IT-", candidate, turned.sheet))
    again, certificate = certify(_turn(turned, link), Act("engine", "IT-", candidate, h.sheet))
    assert certificate.status == ACCEPTED and same_graph(again, g)


# -- the derived rules that join and part lines ----------------------------------

def test_a_copy_joined_beside_its_original_is_split_turned_and_deiterated():
    """The split's edge runs old vertex to new (Def 16.6, p.173: ν′(e′) =
    (v, v′)); iteration's runs copy to old. One turn lies between them."""
    g = parse_egif("*x (P x) (P x)")
    candidate = _edges(g, "P")[:1]
    with recording() as seen:
        h, derivation = derived_rules.deiterate_joined(g, candidate)
    assert derivation == ["SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-"]
    assert same_graph(h, parse_egif("*x (P x)"))
    assert [c.status for c, _g, _h in seen] == [ACCEPTED] * 3
    record = from_recording(seen, g, h)
    assert recheck(record, g, h) == (ACCEPTED, "")


def test_a_copy_joined_under_a_cut_is_split_twice_turned_deiterated_and_merged():
    g = parse_egif("*x (P x) ~[ (P x) ]")
    inner = [e for e in _edges(g, "P") if g.get_context(e) != g.sheet]
    h, derivation = derived_rules.deiterate_joined(g, inner)
    assert derivation == ["SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"]
    assert same_graph(h, parse_egif("*x (P x) ~[ ]"))


def test_iterating_and_joining_still_reaches_the_shared_line():
    g = parse_egif("*x (P x) ~[ ]")
    cut = next(iter(g.Cut)).id
    with recording() as seen:
        h, derivation = derived_rules.iterate_and_join(g, _edges(g, "P"), cut)
    assert derivation == ["ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]
    assert same_graph(h, parse_egif("*x (P x) ~[ (P x) ]"))
    assert [c.status for c, _g, _h in seen] == [ACCEPTED] * 4


def test_joining_and_parting_undo_each_other():
    g = parse_egif("*x (P x) ~[ ]")
    cut = next(iter(g.Cut)).id
    joined, _ = derived_rules.iterate_and_join(g, _edges(g, "P"), cut)
    inner = [e for e in _edges(joined, "P") if joined.get_context(e) != joined.sheet]
    parted, _ = derived_rules.deiterate_joined(joined, inner)
    assert same_graph(parted, g)


# -- the gate's correspondence clause --------------------------------------------

def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


def test_what_the_rule_produces_draws_and_reads_back():
    """A turned identity edge is drawn as the line it was: a line of identity
    has no direction on the page, which is Dau's point (p.129: "the
    orientation of the edge is of no significance")."""
    for text in ("*x *y (= x y) (P x) (Q y)", "*x (P x) ~[ *y (= x y) (Q y) ]"):
        g = parse_egif(text)
        (e,) = _edges(g, "=")
        assert _draws_and_reads_back(_turn(g, e)), text
    _g, linked, *_ = _iterated_with_a_link()
    assert _draws_and_reads_back(linked)
