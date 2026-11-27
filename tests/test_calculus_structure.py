"""Structure (spec 2026-09-10 §5.2): a rule changes what it licenses, and
nothing else; the result is an EGI; the B-min maps travel with it."""
from dataclasses import replace

import pytest
from frozendict import frozendict

import eg_navigation as nav
from calculus_apply import Outcome, apply_move
from calculus_enum import DEFAULT_BOUNDS, tier_a
from dau_kernel import expected, iterate, maps_carried
from calculus_layers import structure
from calculus_ledger import Failure, assert_extent, check_ledger, ledgered
from dau_kernel import Move
from calculus_run import Record, run
from egif_parser_dau import parse_egif
from tarski import dominating_nodes


def _rec(g, m, result):
    return Record("A", "hand", g, m, "hand|key", Outcome(True, result, ""), True, "")


def test_the_instrument_catches_a_rule_that_does_nothing():
    # The shape of the HEAVY_DOT defect found while planning (a second
    # application reports success and inserts nothing), built by hand so the
    # instrument is tested, not the engine.
    g = parse_egif("~[ (P *x) ]")
    c = next(iter(g.Cut)).id
    label, detail = structure(_rec(g, Move("VERTEX_INS", (), c), g), {})
    assert detail and "licensed change" in detail


def test_the_instrument_catches_a_line_moved_inward():
    g = parse_egif("(P *x) ~[ (Q x) ]")
    bad = parse_egif("~[ (P *x) (Q x) ]")
    p = next(e for e in g.nu if g.rel[e] == "P")
    label, detail = structure(_rec(g, Move("IT+", (p,), next(iter(g.Cut)).id), bad), {})
    assert detail


def test_the_iterate_helper_keeps_a_vertex_outside_the_copy():
    """The helper copies exactly what it is handed; the licensed IT+ hands it
    the completion (next test), so this form is no longer a licensed result."""
    g = parse_egif("(P *x) ~[ ]")
    p = next(iter(g.nu))
    h = iterate(g, (p,), next(iter(g.Cut)).id)
    assert nav.same_graph(h, parse_egif("(P *x) ~[ (P x) ]"))
    assert nav.same_graph(expected(g, Move("IT+", (p,), next(iter(g.Cut)).id)),
                          parse_egif("(P *x) ~[ (P *y) ]"))


def test_iteration_within_its_context_has_one_licensed_form():
    """{e1} is not a Def 12.10 subgraph (p.134: V_e ⊆ V′); its completion
    {e1, v1} is, and iteration copies every vertex of it (Def 15.2, p.166:
    V′ := V×{1} ∪ V0×{2}). Until 2026-11-26 the reuse form — W_v = {v1}
    followed by a merge (Def 16.6, p.175) — was accepted as the same step;
    the author ruled it conformed (R11). It is two steps now."""
    g = parse_egif("*x (P x)")
    m = Move("IT+", (next(iter(g.nu)),), g.sheet)
    assert structure(_rec(g, m, parse_egif("*x *y (P x) (P y)")), {})[1] is None
    assert structure(_rec(g, m, parse_egif("*x (P x) (P x)")), {})[1]
    assert structure(_rec(g, m, parse_egif("*x *y (P x) (P y) (P y)")), {})[1]


def test_iteration_copies_every_vertex_not_some():
    """Task 10 (foaf_core) found the engine reusing one line of (R x y) and
    copying the other, and the suite then accepted every per-vertex mix. Only
    the copy of both is one IT+ now (R11)."""
    g = parse_egif("*x *y (R x y)")
    m = Move("IT+", (next(iter(g.nu)),), g.sheet)
    assert structure(_rec(g, m, parse_egif("*x *y *z *w (R x y) (R z w)")), {})[1] is None
    for text in ("*x *y (R x y) (R x y)", "*x *y *z (R x y) (R z y)",
                 "*x *y *z (R x y) (R x z)", "*x *y (R x y) (R y x)"):
        assert structure(_rec(g, m, parse_egif(text)), {})[1], text


def test_iteration_with_a_link_has_the_link_in_its_licensed_form():
    """Def 15.2 (p.166): for w ∈ W_v a fresh identity edge ((w, 1), (v, 2)) in
    the target. Without the edge, or hung the wrong way round, it differs."""
    g = parse_egif("*x (P x) (Q x)")           # Q tells the original from its copy
    (x,) = (v.id for v in g.V)
    p = next(e for e in g.nu if g.rel[e] == "P")
    m = Move("IT+", (p,), g.sheet, links=((x, x),))
    assert structure(_rec(g, m, parse_egif("*x *y (P x) (Q x) (P y) (= x y)")), {})[1] is None
    assert structure(_rec(g, m, parse_egif("*x *y (P x) (Q x) (P y)")), {})[1]
    assert structure(_rec(g, m, parse_egif("*x *y (P x) (Q x) (P y) (= y x)")), {})[1]


def test_expected_results_carry_the_maps():
    """Task 10: the expected-result builders kept no B-min maps, so on a
    maps-bearing corpus graph every licensed INS/DC+/VERTEX_INS result
    'differed' from the engine's — the suite's defect, not the engine's.

    The graph is no longer given an alphabet and a rho: since 2026-09-24 the
    core derives both from the ink, so setting them would have been discarded
    and this would have tested nothing. A constant vertex now *is* the rho
    entry, which is why the assertion reads the same but is checking that the
    licensed form carried the vertex across rather than a dict alongside it."""
    from dau_kernel import double_cut
    g = parse_egif('(P "a")')
    v = next(iter(g.V)).id
    assert dict(g.rho) == {v: "a"}, "the source's own ink states rho"
    h = double_cut(g, tuple(g.nu), g.sheet)
    assert h.alphabet == g.alphabet and dict(h.rho) == {v: "a"}


def test_double_cut_of_a_cut_named_with_its_contents():
    """Task 7 review: naming a cut with some of its contents names the cut
    alone (Def 12.10, p.134); the raw selection built an invalid graph."""
    from dau_kernel import double_cut
    g = parse_egif("~[ (P *x) ]")
    c = next(iter(g.Cut)).id
    e, v = next(iter(g.nu)), next(iter(g.V)).id
    alone = double_cut(g, (c,), g.sheet)
    assert nav.same_graph(alone, parse_egif("~[ ~[ ~[ (P *x) ] ] ]"))
    for sel in ((c, e, v), (c, e), (c, v)):
        assert nav.same_graph(double_cut(g, sel, g.sheet), alone)


def test_maps_carried_names_what_was_dropped():
    """The instrument bites on each map it still checks, and is silent on the
    one it no longer does.

    Stubs, not graphs: the point is only which attribute comparison names which
    loss. There is no alphabet case because there is no alphabet clause — the
    third assertion holds that absence, so dropping the clause (2026-09-24) is
    recorded here and not merely in a comment. A future reinstatement of an
    alphabet check reddens this line."""
    from types import SimpleNamespace as NS
    before = NS(alphabet=NS(R={"P"}), rho={"v1": "a"}, sort={"v1": "proposition"},
                quotation={"c1": "v1"}, V=[NS(id="v1")], Cut=[NS(id="c1")])
    after = NS(alphabet=None, rho={"v1": None}, sort={}, quotation={},
               V=[NS(id="v1")], Cut=[NS(id="c1")])
    assert maps_carried(before, after) == [
        "rho lost for 1 vertex", "sort lost", "quotation lost"]
    assert maps_carried(before, before) == []
    # An alphabet that loses every relation name it had is NOT a finding.
    lost = NS(alphabet=NS(R=set()), rho={"v1": "a"}, sort={"v1": "proposition"},
              quotation={"c1": "v1"}, V=[NS(id="v1")], Cut=[NS(id="c1")])
    assert maps_carried(before, lost) == []


def _layer(mode):
    lr = run(mode).layers["structure"]
    problems = check_ledger("structure", lr.evaluated_ledgered, lr.failures, mode)
    assert not problems, "\n\n".join(problems)


def test_structure():
    _layer("default")


def _extent(mode):
    """The structure counts, plus how many checked records had a source
    carrying a B-min map (label suffix ``:maps``) — a constant on a vertex, a
    sort, or a quotation, which is exactly what maps_carried still inspects.
    The pin must stay positive or the maps clause is untested again (Task 10
    ruling). Re-read 2026-09-24: the suffix no longer keys off a *stored*
    alphabet (there is none), so tier A is no longer empty of maps-bearing
    records — its enumerated graphs carry constants, and a constant vertex is
    a rho entry. That widens what the clause is exercised on; it does not
    weaken it."""
    counts = dict(sorted(run(mode).layers["structure"].counts.items()))
    counts["maps-bearing records"] = sum(v for k, v in counts.items() if k.endswith(":maps"))
    assert counts["maps-bearing records"] > 0, "the maps clause was never exercised"
    return counts



def test_structure_extent():
    assert_extent("default:structure", _extent("default"))


@pytest.mark.exhaustive
def test_structure_exhaustive():
    _layer("exhaustive")


@pytest.mark.exhaustive
def test_structure_extent_exhaustive():
    assert_extent("exhaustive:structure", _extent("exhaustive"))


def test_a_no_op_ligature_move_is_now_a_failure():
    """The defect shape the suite could not see: success that changes nothing."""
    g = parse_egif('(= "a" "b")')
    m = Move("RETRACT_LIGATURE", tuple(sorted(v.id for v in g.V)), g.sheet)
    rec = Record("A", "hand", g, m, "hand|noop", Outcome(True, g, ""), None, "not judged")
    label, detail = structure(rec, {})
    # The `:maps` suffix rides on the kind: this source has two constants, so
    # maps_carried has a rho clause to check on it (before 2026-09-24 rho was
    # stored and the parser's was empty here, so the label ended at the kind).
    assert label == "RETRACT_LIGATURE:egi-only:maps"
    assert detail and "changes nothing" in detail


def test_a_ligature_move_that_drops_a_relation_is_a_failure():
    g = parse_egif('(P "a") (= "a" "b")')
    h = parse_egif('(= "a" "b")')          # the P edge has vanished
    m = Move("MOVE_BRANCHES", tuple(sorted(v.id for v in g.V)), g.sheet)
    rec = Record("A", "hand", g, m, "hand|dropped", Outcome(True, h, ""), None, "not judged")
    assert "relations" in structure(rec, {})[1]


def test_split_must_add_one_vertex_and_one_identity_edge():
    """A genuine +2/+2 result (not the identical-object stand-in, which would
    also trip 'changes nothing' and leave this clause untested in isolation):
    two fresh vertices and two identity edges where Def 16.6 (p.175) licenses
    exactly one of each."""
    g = parse_egif("(P *x) (Q x)")
    bad = parse_egif("(P *x) (Q x) (= x *y) (= x *z)")
    m = Move("SPLIT_VERTEX", (sorted(v.id for v in g.V)[0],), g.sheet)
    rec = Record("A", "hand", g, m, "hand|split", Outcome(True, bad, ""), None, "not judged")
    assert "+1 vertex" in structure(rec, {})[1]


def test_a_real_retraction_passes_its_postconditions():
    """`(= "a" "b")` retracted to one vertex: fewer vertices, no identity edge
    left, and the non-identity relations untouched (there are none)."""
    g = parse_egif('(= "a" "b")')
    h = parse_egif('"a"')
    m = Move("RETRACT_LIGATURE", tuple(sorted(v.id for v in g.V)), g.sheet)
    rec = Record("A", "hand", g, m, "hand|real", Outcome(True, h, ""), None, "not judged")
    assert structure(rec, {})[1] is None


def test_rearrange_ligature_may_choose_the_same_shape():
    """Def 16.4 (p.174) replaces a ligature (W,F) with a FRESH (W',F') that
    realizes the same partition; Cor 16.5 (p.175) says only that the result is
    syntactically equivalent, never that F' differs from F. With a 2-vertex
    ligature there is exactly one tree connecting them, so a genuine
    rearrangement is necessarily isomorphic to the source — licensed, not a
    no-op defect. Pinned to the engine's own output (a fresh edge id), the
    live instance found in Step 5 (A|813a0c4dfed7030b#0|REARRANGE_LIGATURE|...),
    not the identical-object stand-in."""
    g = parse_egif('(= "a" "b")')
    v1, v2 = sorted(v.id for v in g.V)
    m = Move("REARRANGE_LIGATURE", (v1, v2), g.sheet)
    outcome = apply_move(g, m)
    assert outcome.applied
    rec = Record("A", "hand", g, m, "hand|rearrange-same-shape", outcome, None, "not judged")
    assert structure(rec, {})[1] is None


def test_rearrange_ligature_reshape_preserves_partition_and_hooks():
    """A genuine 3-vertex reshape (beyond the 2-vertex degenerate case above):
    the real engine's own output on a path ligature carrying a hook, checked
    against Def 16.4 (p.174) / Cor 16.5 (p.175) independently of the engine's
    own partition self-check (ligature_manipulation_rules.py).

    A CONSTANT path, selected by label: rearrangement adds and removes no
    vertex, so Def 24.10's genericity condition (p.270) does not reach it —
    Def 24.9 (p.269) lets a ligature mix generic and constant vertices."""
    g = parse_egif('(P "a") (= "a" "b") (= "b" "c")')
    labels = {v.label: v.id for v in g.V}
    m = Move("REARRANGE_LIGATURE", (labels["a"], labels["b"]), g.sheet)
    outcome = apply_move(g, m)
    assert outcome.applied
    rec = Record("A", "hand", g, m, "hand|rearrange-reshape", outcome, None, "not judged")
    assert structure(rec, {})[1] is None


def test_rearrange_ligature_split_partition_is_reported():
    """Cor 16.5 (p.175): a rearranged ligature must 'keep connected' — the
    same co-denotation partition must survive. Built by hand: the b-c
    identity edge of an a-b-c ligature silently dropped, splitting one
    3-vertex ligature into {a,b} and {c}."""
    g = parse_egif('(= "a" "b") (= "b" "c")')
    labels = {v.label: v.id for v in g.V}
    a, b, c = labels["a"], labels["b"], labels["c"]
    drop = next(e for e in g.nu if g.rel[e] == "=" and set(g.nu[e]) == {b, c})
    new_area = dict(g.area)
    new_area[g.sheet] = frozenset(new_area[g.sheet] - {drop})
    h = replace(g, E=frozenset(e for e in g.E if e.id != drop),
                nu=frozendict({e: v for e, v in g.nu.items() if e != drop}),
                rel=frozendict({e: r for e, r in g.rel.items() if e != drop}),
                area=frozendict(new_area))
    m = Move("REARRANGE_LIGATURE", (a, b), g.sheet)
    rec = Record("A", "hand", g, m, "hand|rearrange-split", Outcome(True, h, ""), None, "not judged")
    detail = structure(rec, {})[1]
    assert detail and "partition" in detail


def test_core_dominating_nodes_check_agrees_with_dau():
    """Def 12.5 is part of what an EGI is. The core's has_dominating_nodes was
    found inverted while planning; its disagreements are ledgered here."""
    known = ledgered("core-dominating")
    failures, evaluated = [], set()
    for gname, g in tier_a(DEFAULT_BOUNDS).graphs:
        key = f"A|{gname}|graph"
        if key in known:
            evaluated.add(key)
        if g.has_dominating_nodes() != dominating_nodes(g):
            failures.append(Failure("core-dominating", key,
                                    f"core says {g.has_dominating_nodes()}, Def 12.5 says {dominating_nodes(g)}"))
    problems = check_ledger("core-dominating", evaluated, failures)
    assert not problems, "\n\n".join(problems)


def test_the_core_check_now_agrees_with_dau():
    """Def 12.5 (p.125): ctx(e) <= ctx(v). The helper tested the relation
    backwards and passed any edge on the sheet. Since Task 10 the core also
    enforces it at construction, so the unlawful graph cannot be built."""
    from frozendict import frozendict
    from egi_core_dau import Cut, Edge, RelationalGraphWithCuts, Vertex
    lawful = parse_egif("[*x] ~[ (Q x) ]")
    assert lawful.has_dominating_nodes()
    with pytest.raises(ValueError, match=r"Dominating nodes violated \(Def 12\.5\)"):
        RelationalGraphWithCuts(
            V=frozenset({Vertex("v1")}), E=frozenset({Edge("e1")}),
            nu=frozendict({"e1": ("v1",)}), sheet="S", Cut=frozenset({Cut("c1")}),
            area=frozendict({"S": frozenset({"e1", "c1"}), "c1": frozenset({"v1"})}),
            rel=frozendict({"e1": "P"}))


def test_the_core_check_says_no_when_given_a_graph_that_violates_def_12_5(monkeypatch):
    """The helper's **negative** case, which nothing in the suite had.

    Added 2026-09-21 (docket 6h). Since `d20b700` enforces Def 12.5 at
    construction, no unlawful graph can be built — so `has_dominating_nodes` was
    only ever asked about graphs that satisfy it, and a helper hard-wired to
    `return True` would have passed every test in the repository. That is not
    unmeasured but *unmeasurable* at the normal seam, and it matters because
    this helper was found **inverted** once already (`9482d2c`): it tested the
    relation backwards and passed any edge on the sheet.

    The seam is the one `test_parsers_place_vertices_before_edges` already uses
    — suppress construction-time validation, build the violator underneath it,
    and ask the helper directly. Dau Def 12.5 (p.125) requires ctx(e) ≤ ctx(v)
    for every vertex the edge hooks; here the edge sits on the sheet while its
    only vertex is inside a cut, so the edge is *not* dominated.
    """
    from frozendict import frozendict

    import egi_core_dau as core
    from egi_core_dau import Cut, Edge, RelationalGraphWithCuts, Vertex

    monkeypatch.setattr(RelationalGraphWithCuts, "_validate_dau_constraints",
                        lambda self: None)
    unlawful = RelationalGraphWithCuts(
        V=frozenset({Vertex("v1")}), E=frozenset({Edge("e1")}),
        nu=frozendict({"e1": ("v1",)}), sheet="S", Cut=frozenset({Cut("c1")}),
        area=frozendict({"S": frozenset({"e1", "c1"}), "c1": frozenset({"v1"})}),
        rel=frozendict({"e1": "P"}))

    assert unlawful.has_dominating_nodes() is False, (
        "the core helper accepts a graph whose edge is not dominated by its "
        "vertex — the shape it was once inverted on")
    assert dominating_nodes(unlawful) is False, "the Dau oracle must agree"


def test_a_lawful_hook_move_is_accepted():
    """Def 12.9 (p.128): a hook may be replaced by a vertex whose context
    encloses the edge's. The inverted helper refused exactly this."""
    g = parse_egif("[*x] ~[ [*y] (Q y) ]")
    outer = next(v.id for v in g.V if g.get_context(v.id) == g.sheet)
    edge = next(iter(g.E)).id
    moved = g.replace_vertex_on_hook(edge, 1, outer)
    assert moved.nu[edge] == (outer,)
