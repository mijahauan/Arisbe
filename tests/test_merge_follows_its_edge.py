"""A merge erases the vertex at its edge's second end — worked cases (R27).

Dau's merging rule names its identity edge with an orientation and says which
end goes (Def 16.6, p.174):

    "Let e ∈ E^id be an identity-edge with ν(e) = (v1, v2) such that
    ctx(v1) ≥ ctx(e) = ctx(v2). Then v2 may be merged into v1, i.e. v2 and e
    are erased and, for every edge e ∈ E, e|ᵢ = v2 is replaced by e|ᵢ = v1."

Until 2026-11-30 the kernel and the engine took the edge whichever way it ran:
"v₁ and v₂ are e's own ends". With a rule that turns an identity edge round
(Def 12.14, p.137; ORIENT_IDENTITY) that is "turn, then merge" accepted as one
step — the pattern the author ruled against for iteration's link (R20). Put
with two other places that take an edge either way, the author ruled on
2026-11-30: "conform the merge and keep the other two." The other two are the
second iteration clause ("an identity-edge between v and w", p.162) and the
constant identity rule, whose wording is symmetric; they are held as they were
at the end of this file.

Each case goes through the door, so the kernel judges what the engine did.
"""
import pytest
from frozendict import frozendict

import derived_rules
import tarski
from calculus_certify import Act, EngineRefusal, certify, recording
from certificate_record import from_recording, recheck
from dau_kernel import ACCEPTED, REJECTED, Move, check_step, legal, merge_into, same_graph
from egi_core_dau import RelationalGraphWithCuts
from egif_parser_dau import parse_egif
from formal_transformation_rules import TransformationContext
from vertex_splitting_merging_rules import VertexMergingRule


def _identity(g):
    (e,) = sorted(e for e in g.nu if g.rel[e] == "=")
    return e


def _with_edge(g, edge, ends):
    """``g`` with ν(edge) set to ``ends`` — built from the data model, so the
    orientation under test is the one written here and not a parser's."""
    nu = dict(g.nu)
    nu[edge] = tuple(ends)
    return RelationalGraphWithCuts(V=g.V, E=g.E, nu=frozendict(nu), sheet=g.sheet, Cut=g.Cut,
                                   area=g.area, rel=g.rel)


def _merge(g, kept, erased, edge):
    return certify(g, Act("merge-checked", "MERGE_VERTICES", (kept, erased, edge)))


def _equivalent(g, h) -> bool:
    relations, constants = tarski.vocabulary(g, h)
    for size in (1, 2, 3):
        structures, _ = tarski.universe(relations, constants, size, cap=4096, sample_n=64, seed=1)
        if tarski.model_set(g, structures) != tarski.model_set(h, structures):
            return False
    return True


def _two_lines():
    """``*x *y (= x y) (P x) (Q y)`` with ν(e) = (first, second)."""
    g = parse_egif("*x *y (= x y) (P x) (Q y)")
    e = _identity(g)
    first, second = g.nu[e]
    return g, e, first, second


# -- the rule (Def 16.6, p.174) --------------------------------------------------

def test_the_vertex_at_the_edge_s_second_end_is_merged_away():
    g, e, first, second = _two_lines()
    h, certificate = _merge(g, first, second, e)
    assert certificate.status == ACCEPTED, certificate.why
    assert second not in {v.id for v in h.V} and e not in h.nu
    assert same_graph(h, parse_egif("*x (P x) (Q x)"))
    assert _equivalent(g, h)


def test_the_vertex_at_the_edge_s_first_end_is_not():
    g, e, first, second = _two_lines()

    allowed, why = legal(g, Move("MERGE_VERTICES", (second, first, e)))
    assert allowed is False
    assert "ORIENT_IDENTITY" in why and "p.137" in why and "p.174" in why

    with pytest.raises(EngineRefusal) as refusal:
        _merge(g, second, first, e)
    assert "ORIENT_IDENTITY" in str(refusal.value)

    # The graph that merge would leave, offered as the step, is not accepted:
    # it is two steps of the calculus, a turn and a merge.
    would_be = merge_into(g, second, first, e)
    verdict = check_step(g, Move("MERGE_VERTICES", (second, first, e)), would_be)
    assert verdict.status == REJECTED


def test_turned_first_the_other_vertex_is_merged_away():
    g, e, first, second = _two_lines()
    turned, turn = certify(g, Act("engine", "ORIENT_IDENTITY", (e,)))
    assert turn.status == ACCEPTED and turned.nu[e] == (second, first)

    h, certificate = _merge(turned, second, first, e)
    assert certificate.status == ACCEPTED, certificate.why
    assert first not in {v.id for v in h.V}
    # On one sheet the two merges leave one graph; which vertex stood is the
    # difference, and a name or a context can make that difference matter.
    assert same_graph(h, parse_egif("*x (P x) (Q x)"))


def test_the_two_steps_are_recorded_as_two_and_recheck():
    g, e, first, second = _two_lines()
    with recording() as seen:
        turned, _ = certify(g, Act("engine", "ORIENT_IDENTITY", (e,)))
        h, _ = _merge(turned, second, first, e)
    record = from_recording(seen, g, h)
    assert [s["rule"] for s in record["steps"]] == ["ORIENT_IDENTITY", "MERGE_VERTICES"]
    assert record["status"] == ACCEPTED
    assert recheck(record, g, h)[0] == ACCEPTED


def test_under_a_cut_the_inner_vertex_goes_and_only_along_an_edge_that_ends_on_it():
    g = parse_egif("*x (P x) ~[ *y (= x y) (Q y) ]")
    e = _identity(g)
    cut = next(c.id for c in g.Cut)
    outer = next(v.id for v in g.V if g.get_context(v.id) == g.sheet)
    inner = next(v.id for v in g.V if g.get_context(v.id) == cut)

    toward_inner = _with_edge(g, e, (outer, inner))
    h, certificate = _merge(toward_inner, outer, inner, e)
    assert certificate.status == ACCEPTED, certificate.why
    assert same_graph(h, parse_egif("*x (P x) ~[ (Q x) ]"))

    toward_outer = _with_edge(g, e, (inner, outer))
    # The edge ends on the outer vertex: merging the inner one away wants a turn …
    assert legal(toward_outer, Move("MERGE_VERTICES", (outer, inner, e)))[0] is False
    with pytest.raises(EngineRefusal):
        _merge(toward_outer, outer, inner, e)
    # … and merging the outer one away is no merge at all: ctx(e) ≠ ctx(v₂).
    allowed, why = legal(toward_outer, Move("MERGE_VERTICES", (inner, outer, e)))
    assert allowed is False and "ctx(e) = ctx(v₂)" in why


def test_a_name_is_kept_whichever_way_the_edge_runs():
    g = parse_egif('*y (P y) (= y "a")')
    e = _identity(g)
    generic = next(v.id for v in g.V if v.is_generic)
    named = next(v.id for v in g.V if not v.is_generic)

    toward_generic = _with_edge(g, e, (named, generic))
    h, certificate = _merge(toward_generic, named, generic, e)
    assert certificate.status == ACCEPTED, certificate.why
    assert same_graph(h, parse_egif('(P "a")'))

    toward_named = _with_edge(g, e, (generic, named))
    # The generic vertex is at the first end: turn the edge, then merge it away.
    assert legal(toward_named, Move("MERGE_VERTICES", (named, generic, e)))[0] is False
    # The named vertex is at the second end, and its name would be lost.
    allowed, why = legal(toward_named, Move("MERGE_VERTICES", (generic, named, e)))
    assert allowed is False and "name" in why


# -- the engine's unordered way (two vertices named, no order) --------------------

def _unordered(g, a, b):
    polarity, depth = g.area_polarity(g.sheet)
    context = TransformationContext(source_egi=g, target_area=g.sheet,
                                    selected_subgraph=frozenset({a, b}),
                                    area_polarity=polarity, nesting_depth=depth)
    return VertexMergingRule().apply_transformation(context)


def test_two_vertices_named_without_an_order_merge_as_their_edge_runs():
    g, e, first, second = _two_lines()
    result = _unordered(g, first, second)
    assert result.success, result.error_message
    assert second not in {v.id for v in result.result_egi.V}

    turned = _with_edge(g, e, (second, first))
    result = _unordered(turned, first, second)
    assert result.success, result.error_message
    assert first not in {v.id for v in result.result_egi.V}


def test_without_an_order_a_name_at_the_second_end_is_still_not_lost():
    g = parse_egif('*y (P y) (= y "a")')
    e = _identity(g)
    generic = next(v.id for v in g.V if v.is_generic)
    named = next(v.id for v in g.V if not v.is_generic)
    result = _unordered(_with_edge(g, e, (generic, named)), generic, named)
    assert not result.success
    assert "ORIENT_IDENTITY" in result.error_message


# -- the derived rules still reach their graphs, by Dau's merges ------------------

def _recorded(perform, g):
    with recording() as seen:
        h, steps = perform(g)
    record = from_recording(seen, g, h)
    assert record["status"] == ACCEPTED, record
    assert recheck(record, g, h)[0] == ACCEPTED
    assert [s["rule"] for s in record["steps"]] == list(steps)
    return h, list(steps)


def test_iterating_and_joining_reaches_the_shared_line_by_merges_that_follow_their_edges():
    g = parse_egif("*x (P x) ~[ (Q x) ]")
    cut = next(c.id for c in g.Cut)
    p = next(e for e in g.nu if g.rel[e] == "P")
    h, steps = _recorded(lambda graph: derived_rules.iterate_and_join(graph, [p], cut), g)
    assert same_graph(h, parse_egif("*x (P x) ~[ (Q x) (P x) ]"))
    assert set(steps) <= derived_rules.ITERATE_AND_JOIN_RULES

    beside = parse_egif("*x (P x)")
    p = next(iter(beside.nu))
    h, steps = _recorded(
        lambda graph: derived_rules.iterate_and_join(graph, [p], graph.sheet), beside)
    assert same_graph(h, parse_egif("*x (P x) (P x)"))
    assert set(steps) <= derived_rules.ITERATE_AND_JOIN_RULES


def test_an_outer_line_is_iterated_and_joined_by_merges_that_follow_their_edges():
    g = parse_egif("*x ~[ (P x) ~[ (Q x) ] ]")
    outer = next(c.id for c in g.Cut if g.get_context(c.id) == g.sheet)
    inner = next(c.id for c in g.Cut if g.get_context(c.id) == outer)
    p = next(e for e in g.nu if g.rel[e] == "P")
    h, steps = _recorded(lambda graph: derived_rules.iterate_and_join(graph, [p], inner), g)
    assert same_graph(h, parse_egif("*x ~[ (P x) ~[ (Q x) (P x) ] ]"))
    assert set(steps) <= derived_rules.ITERATE_AND_JOIN_RULES


def test_a_joined_copy_is_deiterated_by_merges_that_follow_their_edges():
    for text, left in (("*x (P x) ~[ (P x) ]", "*x (P x) ~[ ]"),
                       ("*x ~[ (P x) ~[ (P x) ] ]", "*x ~[ (P x) ~[ ] ]"),
                       ('(P "a") ~[ (P "a") ]', '(P "a") ~[ ]')):
        g = parse_egif(text)
        deepest = max((c.id for c in g.Cut), key=lambda c: g.area_polarity(c)[1])
        candidate = next(e for e in g.area[deepest] if e in g.nu)
        h, steps = _recorded(
            lambda graph: derived_rules.deiterate_joined(graph, [candidate]), g)
        assert same_graph(h, parse_egif(left)), text
        assert set(steps) <= derived_rules.DEITERATE_JOINED_RULES, text


def test_two_lines_of_one_name_are_joined_by_merges_that_follow_their_edges():
    g = parse_egif('(P "a") ~[ (Q "a") ]')
    # One constant, one line is the parser's normal form; part the two lines by
    # hand, as an admission into a cell leaves them, and join them again.
    q = next(e for e in g.nu if g.rel[e] == "Q")
    cut = next(c.id for c in g.Cut)
    parted = g.with_vertex_in_context(
        type(next(iter(g.V)))(id="v_second_a", label="a", is_generic=False), cut)
    parted = _with_edge(parted, q, ("v_second_a",))
    members = [v.id for v in parted.V]
    h, steps = _recorded(
        lambda graph: derived_rules.join_constant_lines(graph, members)[:2], parted)
    assert same_graph(h, g)
    assert set(steps) <= derived_rules.CONSTANT_JOIN_RULES


def test_the_constant_identity_rule_scribes_its_link_in_the_order_its_vertices_are_named():
    """Either way is the rule's (below), so the way is the caller's to name —
    and ``join_constant_lines`` names the hub first, so that the link ends on
    the vertex its merge erases and the join needs no turn whatever ids the
    two vertices were minted with."""
    g = parse_egif('(P "a") ~[ (Q "a") ]')
    cut = next(c.id for c in g.Cut)
    q = next(e for e in g.nu if g.rel[e] == "Q")
    parted = g.with_vertex_in_context(
        type(next(iter(g.V)))(id="v_second_a", label="a", is_generic=False), cut)
    parted = _with_edge(parted, q, ("v_second_a",))
    first = next(v.id for v in parted.V if v.id != "v_second_a")
    for ends in ((first, "v_second_a"), ("v_second_a", first)):
        h, certificate = certify(parted, Act("engine", "CONSTANT_IDENTITY", ends, cut))
        assert certificate.status == ACCEPTED, certificate.why
        (edge,) = [e for e in h.nu if h.rel[e] == "="]
        assert h.nu[edge] == ends


# One id that sorts before every minted id ("v_" and hex digits) and one after.
@pytest.mark.parametrize("second_id", ["v_!sorts_first", "v_~sorts_last"])
def test_the_join_of_two_lines_of_one_name_does_not_depend_on_their_ids(second_id):
    g = parse_egif('(P "a") ~[ (Q "a") ]')
    cut = next(c.id for c in g.Cut)
    q = next(e for e in g.nu if g.rel[e] == "Q")
    parted = g.with_vertex_in_context(
        type(next(iter(g.V)))(id=second_id, label="a", is_generic=False), cut)
    parted = _with_edge(parted, q, (second_id,))
    h, steps = _recorded(
        lambda graph: derived_rules.join_constant_lines(
            graph, [v.id for v in graph.V])[:2], parted)
    assert steps == ["CONSTANT_IDENTITY", "MERGE_VERTICES"]
    assert same_graph(h, g)


# -- the two places the ruling keeps as they were ----------------------------------

def test_the_second_iteration_clause_takes_its_edge_either_way():
    """"An identity-edge between v and w" (p.162): the clause names no order."""
    g = parse_egif("*x ~[ ]")
    cut = next(c.id for c in g.Cut)
    (x,) = [v.id for v in g.V]
    h, certificate = certify(g, Act("engine", "ITERATE_VERTEX", (x,), cut))
    assert certificate.status == ACCEPTED
    (edge,) = [e for e in h.nu if h.rel[e] == "="]
    turned = _with_edge(h, edge, h.nu[edge][::-1])
    assert check_step(g, Move("ITERATE_VERTEX", (x,), cut), turned).status == ACCEPTED


def test_the_constant_identity_rule_takes_its_link_either_way():
    """The rule's hypothesis is symmetric in v and w (Def 24.10, p.269)."""
    g = parse_egif('(P "a") ~[ (Q "a") ]')
    cut = next(c.id for c in g.Cut)
    q = next(e for e in g.nu if g.rel[e] == "Q")
    parted = g.with_vertex_in_context(
        type(next(iter(g.V)))(id="v_second_a", label="a", is_generic=False), cut)
    parted = _with_edge(parted, q, ("v_second_a",))
    first = next(v.id for v in parted.V if v.id != "v_second_a")
    h, certificate = certify(parted, Act("engine", "CONSTANT_IDENTITY", (first, "v_second_a"), cut))
    assert certificate.status == ACCEPTED, certificate.why
    (edge,) = [e for e in h.nu if h.rel[e] == "="]
    turned = _with_edge(h, edge, h.nu[edge][::-1])
    move = Move("CONSTANT_IDENTITY", (first, "v_second_a"), cut)
    assert check_step(parted, move, turned).status == ACCEPTED
