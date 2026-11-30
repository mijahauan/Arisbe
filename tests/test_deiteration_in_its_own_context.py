"""IT- finds an original standing in the candidate's own context — worked cases.

The hand-built complement to the enumerated calculus suite for the conformance
arc's Phase 3, item 7. Iteration copies a subgraph into any context
c <= ctx(G0), c = ctx(G0) included (Dau Def 15.2, p.162, 164), and deiteration
erases what iteration could have inserted. So a copy standing BESIDE its
original may be deiterated. Until 2026-11-27 both ways in looked for the
original in strictly enclosing areas only and refused every such move: on the
sheet with "No enclosing areas found", inside a cut with "No isomorphic
original found in enclosing areas". The first test is the hand reproduction of
that ledger entry, ``it-minus-strictly-enclosing-only``.

Two things had to come with it, because the same search now meets them.

- An original in the candidate's own area must be a DIFFERENT subgraph: every
  subgraph is isomorphic to itself.
- The candidate is taken as named (the author's ruling R3). The protocol used
  to close an IT- selection and deiterate the closure: an edge brought its
  vertex and a vertex brought its edges, a larger erasure than the one named,
  and one the kernel rejects. An edge now goes without its vertices, as in
  ERA, and a vertex named without all its edges is refused with the closure
  offered.
"""
import pytest

import dau_kernel
from calculus_certify import Act, certify
from dau_kernel import ACCEPTED, REJECTED, Move, check_step, legal, same_graph
from egif_parser_dau import parse_egif

WAYS = ("protocol", "engine")
COPY_REFUSAL = "No isomorphic original found whose edges reach the same lines"


def _edges(g, rel, area=None):
    return sorted(e for e in g.nu if g.rel[e] == rel
                  and (area is None or g.get_context(e) == area))


def _cuts(g):
    return sorted(c.id for c in g.Cut)


def _area_of(g, selection):
    """The area the candidate stands in: that of an element no selected cut holds."""
    chosen = set(selection)
    return next(g.get_context(x) for x in sorted(chosen) if g.get_context(x) not in chosen)


def _deiterate(g, way, selection):
    return certify(g, Act(way, "IT-", tuple(sorted(selection)), _area_of(g, selection)))


def _accepted(g, way, selection):
    h, certificate = _deiterate(g, way, selection)
    assert certificate.status == ACCEPTED, certificate.why
    return h


def _refused(g, way, selection) -> str:
    with pytest.raises(AssertionError) as refusal:
        _deiterate(g, way, selection)
    return str(refusal.value)


def _is_legal(g, selection):
    return legal(g, Move("IT-", tuple(sorted(selection))))[0]


# -- a copy beside its original -------------------------------------------------

BESIDE = {
    "an edge on the sheet":
        ('(Rain) (Rain)', lambda g: [_edges(g, "Rain")[0]], '(Rain)'),
    "an edge inside a cut":
        ('~[ (Rain) (Rain) ]', lambda g: [_edges(g, "Rain")[0]], '~[ (Rain) ]'),
    "a cut beside its twin":
        ('~[ (Rain) ] ~[ (Rain) ]', lambda g: [_cuts(g)[0]], '~[ (Rain) ]'),
    "a line with its edge":
        ('*x (P x) *y (P y)',
         lambda g: [_edges(g, "P")[0], g.nu[_edges(g, "P")[0]][0]], '*x (P x)'),
    "an isolated line beside another":
        ('*x *y', lambda g: [sorted(v.id for v in g.V)[0]], '*x'),
    "a twin two cuts down":
        ('~[ ~[ (Rain) ] ~[ (Rain) ] ]',
         lambda g: [next(c for c in _cuts(g) if g.get_context(c) != g.sheet)],
         '~[ ~[ (Rain) ] ]'),
}


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("case", sorted(BESIDE))
def test_a_copy_beside_its_original_is_deiterated(case, way):
    """The hand reproduction of ``it-minus-strictly-enclosing-only``: the
    kernel judges each of these legal, and both ways in refused each."""
    text, pick, left = BESIDE[case]
    g = parse_egif(text)
    selection = pick(g)
    assert _is_legal(g, selection) is True
    assert same_graph(_accepted(g, way, selection), parse_egif(left))


@pytest.mark.parametrize("way", WAYS)
def test_a_twin_cut_is_deiterated_however_it_is_named(way):
    """Item 6 left these to item 7: one of two twin cuts on the sheet, named
    alone or with its contents (the tier-A residue of specification 4.3)."""
    g = parse_egif('~[ *x ] ~[ *y ]')
    cut = _cuts(g)[0]
    inside = sorted(g.area[cut])
    for selection in ([cut], [cut] + inside):
        assert same_graph(_accepted(g, way, selection), parse_egif('~[ *x ]'))


@pytest.mark.parametrize("way", WAYS)
def test_an_original_in_an_enclosing_context_is_still_found(way):
    g = parse_egif('(Rain) ~[ (Rain) ~[ (Rain) ] ]')
    inner_cut = next(c for c in _cuts(g) if g.get_context(c) != g.sheet)
    innermost = _edges(g, "Rain", inner_cut)[0]
    assert same_graph(_accepted(g, way, [innermost]), parse_egif('(Rain) ~[ (Rain) ~[ ] ]'))


# -- the original is another subgraph --------------------------------------------

@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("text, pick", [
    ('(Rain)', lambda g: _edges(g, "Rain")),
    ('~[ (Rain) ]', lambda g: _cuts(g)),
    ('(Rain) (Rain)', lambda g: _edges(g, "Rain")),             # both: nothing is left to be the original
    ('(Rain) (Rain) (Rain)', lambda g: _edges(g, "Rain")[:2]),   # two, and one other
])
def test_a_subgraph_is_not_its_own_original(text, pick, way):
    g = parse_egif(text)
    selection = pick(g)
    assert _is_legal(g, selection) is False
    assert "No" in _refused(g, way, selection)


@pytest.mark.parametrize("way", WAYS)
def test_two_copies_go_when_two_originals_stand_beside_them(way):
    g = parse_egif('(Rain) (Rain) (Rain) (Rain)')
    h = _accepted(g, way, _edges(g, "Rain")[:2])
    assert same_graph(h, parse_egif('(Rain) (Rain)'))


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("text, pick", [
    ('~[ (Rain) ] ~[ (Snow) ]', lambda g: [_cuts(g)[0]]),
    ('~[ (Rain) ] ~[ (Rain) (Snow) ]', lambda g: [_cuts(g)[0]]),
    ('(P "a") (P "b")', lambda g: [_edges(g, "P")[0]]),
    # An edge named alone is a copy only of an edge on the very same line.
    ('*x (P x) *y (P y)', lambda g: [_edges(g, "P")[0]]),
])
def test_a_neighbour_that_is_not_a_copy_is_not_an_original(text, pick, way):
    g = parse_egif(text)
    selection = pick(g)
    assert _is_legal(g, selection) is False
    _refused(g, way, selection)


# -- a copy that shares a line with its original ---------------------------------

@pytest.mark.parametrize("way", WAYS)
def test_an_edge_beside_its_twin_on_one_line_is_not_one_deiteration(way):
    """``*x (P x) (P x)``: the candidate is the edge alone, and its original
    hooks the very same vertex, which stands in the original's own context.
    One iteration copies that vertex (Def 15.2, p.164), so this is the inverse
    of iterate, link and merge. From item 7 until the author's ruling R13
    (2026-11-28, "conform") this test held the form as one accepted step, here
    and in a deeper context (``*x (P x) ~[ (P x) ]``); it is refused in both
    now, and ``derived_rules.deiterate_joined`` performs it by recorded steps
    (``tests/test_deiteration_of_a_joined_copy.py``)."""
    import derived_rules

    g = parse_egif('*x (P x) (P x)')
    candidate = [_edges(g, "P")[0]]
    assert _is_legal(g, candidate) is False
    assert "DEITERATE_JOINED" in _refused(g, way, candidate)
    assert same_graph(derived_rules.deiterate_joined(g, candidate)[0], parse_egif('*x (P x)'))
    deeper = parse_egif('*x (P x) ~[ (P x) ]')
    inner = [e for e in _edges(deeper, "P") if deeper.get_context(e) != deeper.sheet]
    assert _is_legal(deeper, inner) is False
    assert "DEITERATE_JOINED" in _refused(deeper, way, inner)
    assert same_graph(derived_rules.deiterate_joined(deeper, inner)[0], parse_egif('*x (P x) ~[ ]'))


@pytest.mark.parametrize("way", WAYS)
def test_a_vertex_cannot_stand_for_the_line_its_own_edge_shares(way):
    """``*x *y (P x) (P x)``, the candidate ``{y, one (P x)}``. No single
    iteration inserts it — a copy of ``{x, (P x)}`` hooks its own vertex — and
    the engine, which wants the candidate isomorphic to its original, has
    always refused. Until R13 the kernel called it legal: it matched hook by
    hook and let ``y`` stand for ``x`` while the candidate's edge hooked ``x``
    itself (ledger entry ``it-minus-source-vertex-is-the-line-the-candidate-
    shares``, 33 keys at the exhaustive bounds, retired with the ruling). The
    same graph is reached by rules that say what they do."""
    import derived_rules

    g = parse_egif('*x *y (P x) (P x)')
    edge = _edges(g, "P")[0]
    shared = g.nu[edge][0]
    isolated = next(v.id for v in g.V if v.id != shared)
    assert _is_legal(g, [edge, isolated]) is False         # the kernel agrees since R13
    assert "No" in _refused(g, way, [edge, isolated])

    # The vertex rule has an entry point in the engine only (Phase 3 item 1).
    h, certificate = certify(g, Act("engine", "VERTEX_ERA", (isolated,), g.sheet))
    assert certificate.status == ACCEPTED
    h, derivation = derived_rules.deiterate_joined(h, [edge])
    assert derivation == ["SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-"]    # the split's edge turned: 2008's link
    assert same_graph(h, parse_egif('*x (P x)'))


# -- the candidate is taken as named (R3) ----------------------------------------

@pytest.mark.parametrize("text, in_cut", [('*y (P y) ~[ *x (P x) ]', True),
                                          ('*x (P x) *y (P y)', False)])
def test_a_vertex_named_without_its_edges_is_refused_and_the_closure_offered(text, in_cut):
    """Until 2026-11-27 the protocol deiterated the closure: named ``x``, it
    erased ``x`` and ``(P x)``. The kernel rejects that as the move named —
    erasing the vertex would leave its edge behind."""
    from rule_interaction import advance_interaction, begin_interaction

    g = parse_egif(text)
    area = next(iter(_cuts(g))) if in_cut else g.sheet
    vertex = sorted(v.id for v in g.V if g.get_context(v.id) == area)[0]
    edge = next(e for e, vs in g.nu.items() if vertex in vs)
    assert _is_legal(g, [vertex]) is False
    for way in WAYS:
        assert "not a closed subgraph" in _refused(g, way, [vertex])

    step = advance_interaction(begin_interaction("IT-", g), [vertex])
    assert not step.valid
    assert step.proposed_selection == frozenset({vertex, edge})
    for way in WAYS:
        h = _accepted(g, way, sorted(step.proposed_selection))
        assert {x.id for x in g.V} - {x.id for x in h.V} == {vertex}


@pytest.mark.parametrize("way", WAYS)
def test_an_edge_named_alone_does_not_bring_its_vertex(way):
    """``*y (P y) ~[ *x (P x) ]``, the inner edge named alone. Its closure
    ``{x, (P x)}`` is a copy of ``{y, (P y)}`` and the protocol used to
    deiterate that; the edge alone is a copy of nothing, since no other edge
    hooks ``x``. The larger graph is not a result of the move named."""
    g = parse_egif('*y (P y) ~[ *x (P x) ]')
    cut = _cuts(g)[0]
    edge = _edges(g, "P", cut)[0]
    vertex = g.nu[edge][0]
    assert _is_legal(g, [edge]) is False
    _refused(g, way, [edge])

    closure_erased = _accepted(g, way, [edge, vertex])
    assert same_graph(closure_erased, parse_egif('*y (P y) ~[ ]'))
    assert check_step(g, Move("IT-", (edge,)), closure_erased).status == REJECTED


def test_the_step_answers_with_originals_the_rule_will_act_on():
    """The protocol's step used to call any structural match an original and
    leave the copy question to the rule at apply, so a step could say "ready"
    and the apply refuse — and the workshop highlight an original that was
    none. With the candidate's own area searched there are many more such
    neighbours; the step now asks what the rule asks."""
    from rule_interaction import advance_interaction, begin_interaction

    g = parse_egif('(P "a") (P "b")')
    step = advance_interaction(begin_interaction("IT-", g), [_edges(g, "P")[0]])
    assert not step.valid and COPY_REFUSAL in step.message
    assert step.proposed_selection is None

    g = parse_egif('*x (P x) *y (P y)')
    edge, other = _edges(g, "P")
    step = advance_interaction(begin_interaction("IT-", g), [edge, g.nu[edge][0]])
    assert step.valid
    originals = {match[1] for match in step.data["original_matches"]}
    assert originals == {frozenset({other, g.nu[other][0]})}


@pytest.mark.parametrize("text", ['*x (P x) *y (P y)', '(P *a) ~[ (P *b) ~[ (Q *c) ] ]'])
def test_an_edge_that_is_a_copy_only_with_its_line_is_refused_and_that_offered(text):
    """``(P *a) ~[ (P *b) ~[ (Q *c) ] ]``, the inner ``(P b)`` named alone.
    Iteration of ``(P a)`` inserts the edge WITH a line of its own, and that
    pair is what a deiteration takes back. The edge alone is a copy of nothing
    — no other edge hooks ``b``. Until 2026-11-27 the protocol added ``b``
    unasked; it is offered now (R3), and naming it is the move."""
    from rule_interaction import advance_interaction, begin_interaction

    g = parse_egif(text)
    cuts = _cuts(g)
    area = next((c for c in cuts if g.get_context(c) == g.sheet), g.sheet)
    edge = _edges(g, "P", area)[0]
    vertex = g.nu[edge][0]
    assert _is_legal(g, [edge]) is False

    step = advance_interaction(begin_interaction("IT-", g), [edge])
    assert not step.valid
    assert "not an iterated copy" in step.message and vertex in step.message
    assert step.proposed_selection == frozenset({edge, vertex})
    for way in WAYS:
        _refused(g, way, [edge])
        h = _accepted(g, way, sorted(step.proposed_selection))
        assert len(h.V) == len(g.V) - 1 and len(h.nu) == len(g.nu) - 1


def test_the_engine_s_own_way_wants_the_candidate_in_the_area_named():
    """The rule judges a candidate where it stands. Named another area, it
    used to search from there; with the candidate's own area searched that
    would find the wrong original."""
    g = parse_egif('(Rain) ~[ (Rain) ]')
    inner = _edges(g, "Rain", _cuts(g)[0])[0]
    with pytest.raises(AssertionError) as refusal:
        certify(g, Act("engine", "IT-", (inner,), g.sheet))
    assert "does not stand in the area named" in str(refusal.value)


# -- the search leaves the candidate out -------------------------------------------
#
# Added 2026-11-28. The search for an original ran over everything in the
# candidate's area, the candidate included, and threw away afterwards every
# image that touched it. For a cut standing on the sheet that is a search for
# the cut inside itself: every way its contents match one another is found and
# discarded. On the corpus chain states peirce_order_1881:s2, s3 and s4 (37, 47
# and 57 elements, all under the suite's 64-element ceiling) it did not finish
# under two hash seeds of six, and item 9's exhaustive pass stood in it for
# seventeen hours. An original shares no element with the candidate, so the
# candidate is left out of the graph that is searched.

def _watch_subgraph_searches(monkeypatch):
    """Fail on any subgraph search whose host holds an element of its pattern;
    return the list the others are recorded in."""
    import graph_isomorphism_engine as gie
    searched = []

    class Watched(gie.MultiDiGraphMatcher):
        def subgraph_isomorphisms_iter(self):
            shared = set(self.G1.nodes) & set(self.G2.nodes)
            if shared:
                pytest.fail(f"the search for an original ranges over {len(shared)} "
                            f"element(s) of the candidate itself")
            searched.append((self.G1.number_of_nodes(), self.G2.number_of_nodes()))
            return super().subgraph_isomorphisms_iter()

    monkeypatch.setattr(gie, "MultiDiGraphMatcher", Watched)
    return searched


# Each case with what the kernel says of it, written down: a pick that fell on
# another element would otherwise be judged, pass, and test something else.
SEARCHED = [
    ('~[ (Rain) ]', lambda g: _cuts(g), False),                           # a cut alone on the sheet
    ('~[ (Rain) ] ~[ (Rain) ]', lambda g: _cuts(g)[:1], True),            # beside its twin
    ('(Rain) ~[ (Rain) ]', lambda g: _edges(g, "Rain", _cuts(g)[0]), True),   # original in the enclosing area
    # Two that were lawful until R13: each hooks a line standing in its
    # original's own context, which one iteration copies.
    ('~[ (P *x) ~[ (Q x) ] ~[ (Q x) ] ]',
     lambda g: [c for c in _cuts(g) if g.get_context(c) != g.sheet][:1], False),
    ('*x (P x) ~[ ~[ (P x) ] ]',                                          # the edge two cuts down
     lambda g: [e for e in _edges(g, "P") if g.get_context(e) != g.sheet], False),
    # The same two shapes with lines of their own.
    ('~[ (P *z) ~[ (Q *x) ] ~[ (Q *y) ] ]',
     lambda g: [c for c in _cuts(g) if g.get_context(c) != g.sheet][:1], True),
    ('~[ (P *x) ] ~[ ~[ ~[ (P *y) ] ] ]',                                 # a cut three cuts down
     lambda g: [c for c in _cuts(g) if len(dau_kernel.ancestors(g, c)) == 4], True),
]


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("text, pick, lawful", SEARCHED)
def test_the_search_for_an_original_leaves_the_candidate_out(text, pick, lawful, way, monkeypatch):
    g = parse_egif(text)
    selection = pick(g)
    assert len(selection) == 1 and _is_legal(g, selection) is lawful
    _watch_subgraph_searches(monkeypatch)
    if lawful:
        _accepted(g, way, selection)
    else:
        _refused(g, way, selection)


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("state", ["s2", "s3", "s4"])
def test_a_whole_sheet_cut_of_the_corpus_is_refused_without_a_search(state, way, monkeypatch):
    """The moves the exhaustive pass stood in. The cut is everything on the
    sheet, so nothing is left to hold an original and nothing is searched —
    named alone, or with one of its contents (Def 12.10: that is the cut)."""
    from calculus_enum import tier_b_sources
    g = dict(tier_b_sources())[f"peirce_order_1881:{state}"]
    (cut,) = g.area[g.sheet]
    inside = sorted(g.area[cut])[0]
    for selection in ([cut], [cut, inside]):
        assert _is_legal(g, selection) is False
        searched = _watch_subgraph_searches(monkeypatch)
        assert "No" in _refused(g, way, selection)
        assert searched == []


def test_a_disjoint_search_finds_what_the_filtered_search_found():
    """Leaving the candidate out changes the work, not the answer: on every
    stress graph and every unit of it, the images found without the candidate
    are the images of the full search that share no element with it."""
    from calculus_enum import tier_s
    from calculus_rules import units
    from graph_isomorphism_engine import GraphIsomorphismEngine
    from dau_kernel import expand
    engine, compared, found_some = GraphIsomorphismEngine(), 0, 0
    graphs = tier_s() + [(text, parse_egif(text)) for text, _, _ in SEARCHED]
    for _name, g in graphs:
        areas = [g.sheet] + _cuts(g)
        for unit in units(g):
            target = frozenset(expand(g, unit))
            full = {(a, image) for a, image, _ in engine.find_isomorphic_subgraphs(g, target, areas)
                    if image.isdisjoint(target)}
            lean = {(a, image) for a, image, _ in
                    engine.find_isomorphic_subgraphs(g, target, areas, disjoint=True)}
            assert lean == full, (_name, sorted(unit))
            compared += 1
            found_some += bool(full)
    assert compared > 50 and found_some > 5


# -- the gate's correspondence clause ------------------------------------------

def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


@pytest.mark.parametrize("case", sorted(BESIDE))
def test_what_a_same_context_deiteration_leaves_draws_and_reads_back(case):
    """The gate's correspondence clause (§3.3 of LINEAR_GRAPHICAL_CORRESPONDENCE):
    what each newly performed deiteration leaves is laid out by ELK, attested
    and read back from the drawing."""
    text, pick, _left = BESIDE[case]
    g = parse_egif(text)
    assert _draws_and_reads_back(_accepted(g, "protocol", pick(g)))
