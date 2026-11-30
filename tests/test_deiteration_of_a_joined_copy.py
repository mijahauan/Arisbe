"""Deiterating a copy that shares a line with its original — worked cases.

The author's ruling R13 (2026-11-28, "conform"), the mirror of R11. One
iteration copies every vertex of the subgraph (Dau Def 15.2, p.164), so what a
single iteration inserts beside ``*x (P x)`` is ``(P x′)`` on a line of its
own, joined to ``x`` — if at all — by an identity edge the rule itself adds
(the sets W_v). Deiteration erases what iteration "could have inserted". So a
candidate ``(P x)`` hooked onto the very line its original stands on is not
one deiteration: it is the inverse of iterate-link-merge, and it is performed
here by ``derived_rules.deiterate_joined`` as a recorded sequence of Dau's
rules — Def 16.6's split, then the deiteration, then a merge where the copy
stood deeper than its original.

Until this ruling the kernel accepted the shared-line form as one IT− step,
and with it 42 tier-A moves that no single iteration inserts (the ledger's
last entry, ``it-minus-source-vertex-is-the-line-the-candidate-shares``,
reproduced by hand below). It also left unjudged every candidate holding an
identity edge to a vertex outside it — the Θ clause — which is exactly what
iteration with a link inserts; the engine could not undo its own linked IT+.

Each case goes through the door, so the kernel judges what the engine did.
"""
import pytest

import dau_kernel
import derived_rules
from calculus_certify import Act, EngineRefusal, certify, recording, split_unchecked
from certificate_record import from_recording, recheck
from dau_kernel import ACCEPTED, REJECTED, Move, check_step, legal, same_graph
from egi_core_dau import Edge, Vertex
from egif_parser_dau import parse_egif
from vertex_splitting_merging_rules import VertexSplitSpec


def _edges(g, relation):
    return sorted(e for e in g.nu if g.rel[e] == relation)


def _depth(g, x):
    return len(dau_kernel.ancestors(g, g.get_context(x)))


def _deepest(g, relation):
    return max(_edges(g, relation), key=lambda e: _depth(g, e))


def _one_step(g, selection, way="protocol"):
    """IT− of ``selection`` as ONE step, by the protocol or the engine's way."""
    selection = tuple(selection)
    area = g.get_context(dau_kernel.tops(g, dau_kernel.expand(g, selection))[0])
    return certify(g, Act(way, "IT-", selection, area if way == "engine" else None))


def _refused_both_ways(g, selection) -> str:
    said = []
    for way in ("protocol", "engine"):
        with pytest.raises(AssertionError) as refusal:      # EngineRefusal is one
            _one_step(g, selection, way)
        said.append(str(refusal.value))
    return " | ".join(said)


def _joined(g, selection):
    """``deiterate_joined`` with every certificate it earned."""
    with recording() as seen:
        h, derivation = derived_rules.deiterate_joined(g, selection)
    assert [c.status for c, _g, _h in seen] == [ACCEPTED] * len(seen), \
        [(c.steps[0].rule, c.status, c.why) for c, _g, _h in seen]
    assert [c.steps[0].rule for c, _g, _h in seen] == derivation
    return h, derivation, seen


# -- the shared-line form is not one deiteration ------------------------------

def test_a_copy_on_its_original_s_own_line_is_not_one_deiteration():
    """R13's form, beside the original. ``*x (P x) (P x)``: one iteration of
    ``(P x)`` would have inserted ``(P x′)`` on a new line."""
    g = parse_egif("*x (P x) (P x)")
    candidate = [_edges(g, "P")[0]]
    verdict, why = legal(g, Move("IT-", tuple(candidate)))
    assert verdict is False, why
    said = _refused_both_ways(g, candidate)
    assert "DEITERATE_JOINED" in said and "p.164" in said


def test_nor_is_it_one_deiteration_from_a_deeper_context():
    """The move a Beta modus ponens makes: ``*x (P x) ~[ (P x) (Q x) ]``. The
    line stands in the original's own context, the candidate under a cut."""
    g = parse_egif("*x (P x) ~[ (P x) (Q x) ]")
    candidate = [_deepest(g, "P")]
    assert legal(g, Move("IT-", tuple(candidate)))[0] is False
    assert "DEITERATE_JOINED" in _refused_both_ways(g, candidate)


def test_nor_on_a_line_from_a_context_enclosing_the_original():
    """``*x ~[ (P x) ~[ (P x) (Q x) ] ]``: x stands outside the original's
    context, so by Def 12.10 (p.132) no subgraph of that context holds
    ``(P x)`` — neither the original nor the copy is something one iteration
    takes. R13 left this one step, as Arisbe's reading; R21 (2026-11-29)
    conformed it. The derived rule adds a vertex to the ligature (Def 12.14,
    p.137), deiterates, and merges what it added back."""
    g = parse_egif("*x ~[ (P x) ~[ (P x) (Q x) ] ]")
    candidate = [_deepest(g, "P")]
    verdict, why = legal(g, Move("IT-", tuple(candidate)))
    assert verdict is False, why
    assert "DEITERATE_JOINED" in _refused_both_ways(g, candidate)
    h, derivation, _seen = _joined(g, candidate)
    assert same_graph(h, parse_egif("*x ~[ (P x) ~[ (Q x) ] ]"))
    assert derivation.count("IT-") == 1 and "SPLIT_VERTEX" in derivation


def test_a_closed_copy_is_one_deiteration_as_before():
    g = parse_egif("(P *x) ~[ (P *y) ]")
    y = next(v for e in [_deepest(g, "P")] for v in g.nu[e])
    for way in ("protocol", "engine"):
        h, certificate = _one_step(g, [y, _deepest(g, "P")], way)
        assert certificate.status == ACCEPTED, certificate.why
        assert same_graph(h, parse_egif("(P *x) ~[ ]"))


def test_no_single_iteration_inserts_it_and_the_kernel_now_says_so():
    """Was ``it-minus-source-vertex-is-the-line-the-candidate-shares`` (ledger,
    provisional; retired with R13). On ``*x *y (P x) (P x)`` take the candidate
    ``{y, one (P x)}``. The kernel matched it hook by hook to ``{x, the other
    (P x)}``, letting y stand for x while the candidate's edge hooked x
    itself, and called it legal; the engine refused it. No iteration inserts
    it: a copy of ``{x, (P x)}`` hooks its own vertex."""
    g = parse_egif("*x *y (P x) (P x)")
    y = next(v.id for v in g.V if not dau_kernel.edges_on(g, v.id))
    candidate = [y, _edges(g, "P")[0]]
    assert legal(g, Move("IT-", tuple(sorted(candidate))))[0] is False
    with pytest.raises(EngineRefusal):
        _one_step(g, candidate, "engine")
    # The same graph is still reached by rules that say what they do.
    h, _ = certify(g, Act("engine", "VERTEX_ERA", (y,), g.sheet))
    h, derivation, _ = _joined(h, [_edges(h, "P")[0]])
    assert derivation == ["SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-"]
    assert same_graph(h, parse_egif("*x (P x)"))


# -- the Θ clause: what iteration with a link inserts, deiteration erases -----

def _iterated_with_a_link():
    g = parse_egif("*x (P x)")
    x = next(v.id for v in g.V)
    h, certificate = certify(g, Act("engine", "IT+", (_edges(g, "P")[0],), g.sheet, links=((x, x),)))
    assert certificate.status == ACCEPTED
    inserted = sorted((set(h.nu) | {v.id for v in h.V}) - (set(g.nu) | {v.id for v in g.V}))
    return g, h, x, inserted


def test_deiteration_erases_what_iteration_with_a_link_inserted():
    """Def 15.2 (p.164): iteration may join the copy of v to a vertex w in the
    target with wΘv, by an identity edge it adds; "G is derived from G′ by
    deiterating". The candidate is the copy with that edge. Until R13 the
    kernel left it unjudged and the engine could not undo its own move."""
    g, h, _x, inserted = _iterated_with_a_link()
    assert legal(h, Move("IT-", tuple(inserted)))[0] is True
    for way in ("protocol", "engine"):
        back, certificate = _one_step(h, inserted, way)
        assert certificate.status == ACCEPTED, certificate.why
        assert same_graph(back, g)


def test_the_link_is_part_of_the_candidate():
    """The copy without its link would leave the link's edge dangling."""
    _g, h, _x, inserted = _iterated_with_a_link()
    link = next(e for e in inserted if e in h.nu and h.rel[e] == "=")
    without = [e for e in inserted if e != link]
    assert legal(h, Move("IT-", tuple(without)))[0] is False
    with pytest.raises(AssertionError):
        _one_step(h, without, "engine")


def test_a_link_to_a_vertex_that_is_not_theta_related_is_no_copy():
    """``*x *y (P x)`` with ``(P z)`` beside it and ``z`` joined to ``y``: z's
    link reaches a vertex that is not on x's line, so this is not what
    iterating ``{x, (P x)}`` inserts."""
    g = parse_egif("*x *y (P x)")
    x = next(v for e in _edges(g, "P") for v in g.nu[e])
    y = next(v.id for v in g.V if v.id != x)
    h = g.with_vertex_in_context(Vertex("z"), g.sheet)
    h = h.with_edge(Edge("pz"), ("z",), "P", g.sheet)
    h = h.with_edge(Edge("link"), (y, "z"), "=", g.sheet)
    candidate = ("link", "pz", "z")
    assert legal(h, Move("IT-", candidate))[0] is False
    with pytest.raises(AssertionError):
        _one_step(h, candidate, "engine")


def test_a_link_is_scribed_from_the_copy_to_the_vertex_already_there():
    """ν′(e_v,w) = ((v, 2), (w, 1)) (Dau's version of 23 January 2008, p.164;
    the author's ruling R20). The edge the other way round — which the version
    of 13 September 2006 had, and this test held until 2026-11-29 — is not
    what the rule inserts; ORIENT_IDENTITY turns it round first
    (``tests/test_identity_edge_orientation.py``)."""
    g = parse_egif("*x (P x)")
    x = next(v.id for v in g.V)
    h = g.with_vertex_in_context(Vertex("z"), g.sheet)
    h = h.with_edge(Edge("pz"), ("z",), "P", g.sheet)
    candidate = ("link", "pz", "z")
    as_2008 = h.with_edge(Edge("link"), ("z", x), "=", g.sheet)
    as_2006 = h.with_edge(Edge("link"), (x, "z"), "=", g.sheet)
    assert legal(as_2008, Move("IT-", candidate))[0] is True
    assert same_graph(_one_step(as_2008, candidate, "engine")[0], g)
    assert legal(as_2006, Move("IT-", candidate))[0] is False
    with pytest.raises(AssertionError):
        _one_step(as_2006, candidate, "engine")


# -- the derived rule ---------------------------------------------------------

def test_beside_its_original_the_copy_is_split_off_and_deiterated():
    g = parse_egif("*x (P x) (P x)")
    h, derivation, _ = _joined(g, [_edges(g, "P")[0]])
    assert derivation == ["SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-"]
    assert same_graph(h, parse_egif("*x (P x)"))


def test_under_a_cut_the_line_is_carried_in_first_and_merged_back_after():
    """The mirror of ``iterate_and_join``'s four steps into a deeper context."""
    g = parse_egif("*x (P x) ~[ (P x) (Q x) ]")
    h, derivation, _ = _joined(g, [_deepest(g, "P")])
    assert derivation == ["SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"]
    assert same_graph(h, parse_egif("*x (P x) ~[ (Q x) ]"))


def test_a_named_line_keeps_its_name_at_every_step():
    """``(P "a") ~[ (P "a") (Q "a") ]``: the copy of a named vertex is a named
    vertex, so the line is split into two vertices carrying the one constant —
    the inverse of the merge Def 16.6 allows of two such vertices (R2)."""
    g = parse_egif('(P "a") ~[ (P "a") (Q "a") ]')
    h, derivation, seen = _joined(g, [_deepest(g, "P")])
    assert derivation == ["SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"]
    assert same_graph(h, parse_egif('(P "a") ~[ (Q "a") ]'))
    for _c, _before, after in seen:
        assert {v.label for v in after.V if not v.is_generic} == {"a"}
        assert all(not v.is_generic for v in after.V)        # no nameless stand-in on the way


def test_a_candidate_s_own_vertices_go_with_it():
    g = parse_egif("*x (R x *y) (R x *z)")
    r = _edges(g, "R")[0]
    h, derivation, _ = _joined(g, [r, g.nu[r][1]])
    assert derivation == ["SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-"]
    assert same_graph(h, parse_egif("*x (R x *y)"))


def test_two_shared_lines_and_three_hooks():
    """The shape of ``group_identity``'s deiterations."""
    g = parse_egif('(M "e" "f" "f") ~[ (M "e" "f" "f") (Q "e") ]')
    h, derivation, _ = _joined(g, [_deepest(g, "M")])
    assert derivation == (["SPLIT_VERTEX"] * 4 + ["ORIENT_IDENTITY"] * 2 + ["IT-"]
                          + ["MERGE_VERTICES"] * 2)
    assert same_graph(h, parse_egif('(M "e" "f" "f") ~[ (Q "e") ]'))


@pytest.mark.parametrize("text, relation, deeper", [
    ("*x (P x) ~[ (Q x) ]", "P", True),
    ("*x (P x) (Q x)", "P", False),
    ('(P "a") ~[ (Q "a") ]', "P", True),
    ("*x *y (R x y) ~[ (Q x) ]", "R", True),
])
def test_it_undoes_iterate_and_join(text, relation, deeper):
    g = parse_egif(text)
    target = next(c.id for c in g.Cut) if deeper else g.sheet
    before = set(g.nu)
    joined, _ = derived_rules.iterate_and_join(g, _edges(g, relation), target)
    (copy,) = set(joined.nu) - before
    back, _derivation, _ = _joined(joined, [copy])
    assert same_graph(back, g)


def test_a_copy_that_shares_no_line_is_one_deiteration_and_nothing_else():
    g = parse_egif("(P *x) ~[ (P *y) ]")
    edge = _deepest(g, "P")
    h, derivation, _ = _joined(g, [g.nu[edge][0], edge])
    assert derivation == ["IT-"]
    assert same_graph(h, parse_egif("(P *x) ~[ ]"))


def test_what_is_no_copy_of_anything_is_refused():
    g = parse_egif("*x (P x) ~[ (Q x) ]")
    with pytest.raises(AssertionError):
        derived_rules.deiterate_joined(g, [_deepest(g, "Q")])


def test_its_record_holds_every_step_and_rechecks():
    """The certificate a chain step stores for it (specification §5a)."""
    g = parse_egif("*x (P x) ~[ (P x) (Q x) ]")
    h, derivation, seen = _joined(g, [_deepest(g, "P")])
    record = from_recording(seen, g, h)
    assert record["status"] == ACCEPTED
    assert [s["rule"] for s in record["steps"]] == derivation
    assert recheck(record, g, h) == (ACCEPTED, "")


# -- the split's twin ---------------------------------------------------------

def _split(g, vertex, edge, named, new_id="twin"):
    spec = VertexSplitSpec(source_vertex=vertex, target_context=g.get_context(edge),
                           hooks_to_move=[(edge, 0)], new_vertex_id=new_id, named=named)
    return split_unchecked(g, spec)


def test_a_split_s_twin_is_nameless_or_carries_the_name_of_the_vertex_split():
    g = parse_egif('(P "a") ~[ (Q "a") ]')
    a = next(v.id for v in g.V)
    q = _edges(g, "Q")[0]
    plain, certificate = _split(g, a, q, named=False)
    assert certificate.status == ACCEPTED, certificate.why
    assert next(v for v in plain.V if v.id == "twin").is_generic
    named, certificate = _split(g, a, q, named=True)
    assert certificate.status == ACCEPTED, certificate.why
    assert next(v for v in named.V if v.id == "twin").label == "a"


def test_the_kernel_rejects_a_twin_that_carries_another_name():
    """A split that named its new vertex "b" would assert a = b."""
    g = parse_egif('(P "a") ~[ (Q "a") ]')
    a = next(v.id for v in g.V)
    q = _edges(g, "Q")[0]
    cut = g.get_context(q)
    h = g.with_vertex_in_context(Vertex("twin", label="b", is_generic=False), cut)
    h = h.with_edge(Edge("id"), (a, "twin"), "=", cut)
    h = dau_kernel._g(h, V=h.V, E=h.E, nu={**h.nu, q: ("twin",)}, Cut=h.Cut,
                      area=h.area, rel=h.rel)
    move = Move("SPLIT_VERTEX", (a,), cut, hooks=((q, 0),))
    assert check_step(g, move, h).status == REJECTED


def test_the_kernel_rejects_a_named_twin_of_a_nameless_vertex():
    g = parse_egif("*x (P x) ~[ (Q x) ]")
    x = next(v.id for v in g.V)
    q = _edges(g, "Q")[0]
    cut = g.get_context(q)
    h = g.with_vertex_in_context(Vertex("twin", label="a", is_generic=False), cut)
    h = h.with_edge(Edge("id"), (x, "twin"), "=", cut)
    h = dau_kernel._g(h, V=h.V, E=h.E, nu={**h.nu, q: ("twin",)}, Cut=h.Cut,
                      area=h.area, rel=h.rel)
    move = Move("SPLIT_VERTEX", (x,), cut, hooks=((q, 0),))
    assert check_step(g, move, h).status == REJECTED


# -- the gate's correspondence clause -----------------------------------------

def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


def test_every_state_the_derived_rule_passes_through_draws_and_reads_back():
    """Each intermediate is an EGI with a drawing that reads back as itself:
    the split lines, the linked copy, and what the deiteration leaves."""
    for text, relation in [("*x (P x) ~[ (P x) (Q x) ]", "P"),
                           ('(P "a") ~[ (P "a") (Q "a") ]', "P"),
                           ("*x (P x) (P x)", "P")]:
        g = parse_egif(text)
        _h, _derivation, seen = _joined(g, [_deepest(g, relation)])
        for certificate, _before, after in seen:
            assert _draws_and_reads_back(after), (text, certificate.steps[0].rule)
