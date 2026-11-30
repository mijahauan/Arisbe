"""A cut names everything in it — worked cases.

The hand-built complement to the enumerated calculus suite for the conformance
arc's Phase 3, item 6. A subgraph that contains a cut contains the cut's whole
area (Dau Def 12.10, p.132), so a cut named together with some of its contents
names the same subgraph as the cut alone. Until 2026-11-27 the protocol's ERA,
IT+, IT- and DC+ asked that every NAMED element stand in one area and refused
such a selection ("All selected elements must be in the same area"), four
ledger entries of one shape. The first test here is the hand reproduction of
all four.

The engine's own way in (``POST /api/transform/apply``) read the same
selections differently again, rule by rule, and two of its readings were
moves the kernel rejects: a deiteration that matched only the named part of a
cut and erased the whole of it, and an iteration of elements standing in two
areas that copied those in one of them. Both ways now read a selection through
one normaliser, ``subgraph_closure_validator.top_elements``.
"""
import pytest

import dau_kernel
from calculus_certify import Act, certify
from dau_kernel import ACCEPTED, Move, legal, same_graph
from egif_parser_dau import parse_egif
from subgraph_closure_validator import top_elements

WAYS = ("protocol", "engine")


def _cut_holding(g, rel):
    return next(c.id for c in g.Cut if any(g.rel.get(x) == rel for x in g.area[c.id]))


def _edge(g, rel, area):
    return next(x for x in g.area[area] if g.rel.get(x) == rel)


def _inside(g, cut):
    return sorted(dau_kernel.expand(g, [cut]) - {cut})


def _variants(g, cut):
    """The same cut, named four ways."""
    inside = _inside(g, cut)
    direct = sorted(g.area[cut])
    deeper = [x for x in inside if x not in g.area[cut]]
    named = {"with one of its contents": [cut, direct[0]],
             "with everything in it": [cut] + inside}
    if deeper:
        named["with something deeper in it"] = [cut, deeper[-1]]
    return named


def _act(g, way, rule, selection, target):
    """The engine's own way wants the selection's area named where the
    protocol works it out; a caller of either names the same move."""
    if way == "engine" and target is None:
        target = g.get_context(sorted(top_elements(g, selection))[0])
    return Act(way, rule, tuple(selection), target)


def _accepted(g, way, rule, selection, target=None):
    h, certificate = certify(g, _act(g, way, rule, selection, target))
    assert certificate.status == ACCEPTED, certificate.why
    return h


def _refused(g, way, rule, selection, target=None) -> str:
    with pytest.raises(AssertionError) as refusal:
        certify(g, _act(g, way, rule, selection, target))
    return str(refusal.value)


# -- the normaliser ------------------------------------------------------------

def test_the_normaliser_drops_what_a_named_cut_already_brings():
    g = parse_egif('(P "a") ~[ (Q "b") ~[ (R "c") ] ] ~[ (S "d") ]')
    outer, inner, other = _cut_holding(g, "Q"), _cut_holding(g, "R"), _cut_holding(g, "S")
    p, q, r = _edge(g, "P", g.sheet), _edge(g, "Q", outer), _edge(g, "R", inner)

    assert top_elements(g, [outer, q]) == {outer}                 # a child
    assert top_elements(g, [outer, r]) == {outer}                 # a grandchild
    assert top_elements(g, [outer, inner, r]) == {outer}          # a cut inside it
    assert top_elements(g, [outer] + _inside(g, outer)) == {outer}
    # What no named cut brings is kept, wherever it stands.
    assert top_elements(g, [p, outer, q]) == {p, outer}
    assert top_elements(g, [inner, r, q]) == {inner, q}
    assert top_elements(g, [outer, other]) == {outer, other}
    assert top_elements(g, [p, q]) == {p, q}
    assert top_elements(g, []) == frozenset()


def test_the_normaliser_agrees_with_the_kernel_s_reading():
    """The kernel reads a selection as ``tops(expand(selection))``. The
    engine may not import the kernel's, so it has its own; the two are held
    together here, on every selection of up to three elements."""
    from itertools import combinations

    g = parse_egif('(P "a") ~[ (Q "b") ~[ (R "c") ] ] ~[ (S "d") ]')
    ids = sorted(set(dau_kernel.elements(g)) - {g.sheet})
    for n in (1, 2, 3):
        for selection in combinations(ids, n):
            assert top_elements(g, selection) == \
                frozenset(dau_kernel.tops(g, dau_kernel.expand(g, selection))), selection


# -- the four rules, by both ways in ------------------------------------------

ERASABLE = '(P "a") ~[ (Q "b") (T "e") ~[ (R "c") ] ]'
ITERABLE = '~[ (Q "b") (T "e") ~[ (R "c") ] ] ~[ (S "d") ]'
# The copy stands on lines of its own. With names in it — ``~[ (Q "b") (T "e") ]``
# twice, as this read until 2026-11-28 — the two cuts hook the one "b" and the
# one "e" on the sheet, the original's own area, and that is not what one
# iteration inserts (R13): see ``JOINED`` and the test that holds it below.
DEITERABLE = '~[ (Q *x) (T x) ] ~[ (S "d") ~[ (Q *y) (T y) ] ]'
JOINED = '~[ (Q "b") (T "e") ] ~[ (S "d") ~[ (Q "b") (T "e") ] ]'


def _case(rule):
    """(graph, the cut, the move's target) for each rule's worked case."""
    if rule in ("ERA", "DC+"):
        g = parse_egif(ERASABLE)
        return g, _cut_holding(g, "Q"), None
    if rule == "IT+":
        g = parse_egif(ITERABLE)
        return g, _cut_holding(g, "Q"), _cut_holding(g, "S")
    g = parse_egif(DEITERABLE)
    outer = _cut_holding(g, "S")
    return g, next(x for x in g.area[outer] if x in g.area), None


@pytest.mark.parametrize("rule", ["ERA", "DC+", "IT+", "IT-"])
def test_the_protocol_takes_a_cut_named_with_some_of_its_contents(rule):
    """The hand reproduction of the four retired ledger entries,
    ``<rule>-refuses-a-cut-named-with-its-contents``: the kernel judges each
    of these moves legal, and the protocol refused every one."""
    g, cut, target = _case(rule)
    for label, selection in _variants(g, cut).items():
        kernel_target = target if target is not None or rule != "DC+" else g.get_context(cut)
        assert legal(g, Move(rule, tuple(selection), kernel_target))[0] is True, label
        _accepted(g, "protocol", rule, selection, target)


@pytest.mark.parametrize("way", WAYS)
@pytest.mark.parametrize("rule", ["ERA", "DC+", "IT+", "IT-"])
def test_however_the_cut_is_named_the_move_is_the_same(rule, way):
    g, cut, target = _case(rule)
    alone = _accepted(g, way, rule, [cut], target)
    for label, selection in _variants(g, cut).items():
        assert same_graph(_accepted(g, way, rule, selection, target), alone), label


def test_what_the_rules_do_to_the_cut():
    """So that 'the same move' above is not the same nothing."""
    g, cut, _ = _case("ERA")
    assert same_graph(_accepted(g, "protocol", "ERA", [cut, sorted(g.area[cut])[0]]),
                      parse_egif('(P "a")'))
    assert same_graph(_accepted(g, "protocol", "DC+", [cut, sorted(g.area[cut])[0]]),
                      parse_egif('(P "a") ~[ ~[ ~[ (Q "b") (T "e") ~[ (R "c") ] ] ] ]'))
    g, cut, target = _case("IT+")
    h = _accepted(g, "protocol", "IT+", [cut, sorted(g.area[cut])[0]], target)
    # The cut and the cut inside it are copied into the target, ink and all
    # (the copy has its own vertices, so the text is not re-parsed to compare).
    assert len(h.Cut) == len(g.Cut) + 2
    assert sorted(h.rel.values()) == sorted(list(g.rel.values()) + ["Q", "T", "R"])
    copied = [x for x in h.area[target] if x in h.area]
    assert len(copied) == 1 and {h.rel[x] for x in h.area[copied[0]] if x in h.rel} == {"Q", "T"}
    g, cut, _ = _case("IT-")
    h = _accepted(g, "protocol", "IT-", [cut, sorted(g.area[cut])[0]])
    assert len(h.Cut) == len(g.Cut) - 1 and sorted(h.rel.values()) == ["Q", "S", "T"]


def test_an_iteration_with_a_link_takes_the_cut_named_with_its_contents():
    """The form of the IT+ entry that went by the engine's own way (a link has
    no place in the protocol): ``IterationRule`` took as the source the area
    holding the MOST named elements — the cut's interior — and refused the
    target as lying outside it."""
    g = parse_egif('*x ~[ (Q "b") (T "e") (U "f") ] ~[ *y (= x y) ]')
    cut = _cut_holding(g, "Q")
    target = next(c.id for c in g.Cut if c.id != cut)
    x = next(v.id for v in g.V if g.get_context(v.id) == g.sheet and v.is_generic)
    y = next(v.id for v in g.V if g.get_context(v.id) == target)
    alone, _ = certify(g, Act("engine", "IT+", (x, cut), target, links=((x, y),)))
    named = (x, cut) + tuple(_inside(g, cut))
    h, certificate = certify(g, Act("engine", "IT+", named, target, links=((x, y),)))
    assert certificate.status == ACCEPTED, certificate.why
    assert same_graph(h, alone)


# -- two readings of the engine's own way that the kernel rejected --------------

@pytest.mark.parametrize("way", WAYS)
def test_a_deiteration_judges_the_whole_cut_not_the_part_named(way):
    """``~[ (Q "b") (T "e") ]`` is no copy of ``~[ (Q "b") ]``. Until
    2026-11-27 the engine's own way, given the cut and its ``Q`` edge, matched
    those two against the original and erased the cut with the ``T`` edge in
    it — a result the kernel rejects as a deiteration."""
    g = parse_egif('~[ (Q "b") ] ~[ (S "d") ~[ (Q "b") (T "e") ] ]')
    outer = _cut_holding(g, "S")
    inner = next(x for x in g.area[outer] if x in g.area)
    for selection in ([inner], [inner, _edge(g, "Q", inner)], [inner] + _inside(g, inner)):
        assert legal(g, Move("IT-", tuple(selection)))[0] is False
        _refused(g, way, "IT-", selection)


def test_a_cut_standing_on_its_original_s_own_lines_goes_by_the_derived_rule():
    """R13 (2026-11-28). The two cuts of ``JOINED`` hook the one "b" and the
    one "e", which stand on the sheet with the original. One iteration of that
    cut copies both names, so the candidate is not one deiteration, however it
    is named; ``deiterate_joined`` takes it the same way however it is named."""
    import derived_rules

    g = parse_egif(JOINED)
    outer = _cut_holding(g, "S")
    cut = next(x for x in g.area[outer] if x in g.area)
    for label, selection in _variants(g, cut).items():
        assert legal(g, Move("IT-", tuple(selection)))[0] is False, label
        for way in WAYS:
            assert "DEITERATE_JOINED" in _refused(g, way, "IT-", selection), (label, way)
        h, derivation = derived_rules.deiterate_joined(g, selection)
        assert derivation == (["SPLIT_VERTEX"] * 4 + ["ORIENT_IDENTITY"] * 2 + ["IT-"]
                              + ["MERGE_VERTICES"] * 2), label
        # the two names stay on the sheet, where the original's cut hooks them
        assert same_graph(h, parse_egif('"b" "e" ~[ (Q "b") (T "e") ] ~[ (S "d") ]')), label


def test_the_engine_s_own_way_deiterates_a_cut_named_alone():
    """It refused the cut alone and wanted its contents listed, where the
    protocol wanted the reverse."""
    g, cut, _ = _case("IT-")
    assert len(_accepted(g, "engine", "IT-", [cut]).Cut) == len(g.Cut) - 1


@pytest.mark.parametrize("way", WAYS)
def test_an_iteration_of_elements_in_two_areas_is_refused(way):
    """Dau's iteration copies a subgraph of one context (Def 15.2, p.164). Until
    2026-11-27 the engine's own way copied the elements standing in whichever
    area held most of those named and dropped the rest — a smaller move than
    the one named, which the kernel rejects."""
    g = parse_egif('(P "a") ~[ (Q "b") ] ~[ (S "d") ~[ (U "f") ] ]')
    middle, target = _cut_holding(g, "S"), _cut_holding(g, "U")
    selection = [_edge(g, "P", g.sheet), _edge(g, "S", middle)]
    assert legal(g, Move("IT+", tuple(selection), target))[0] is False
    message = _refused(g, way, "IT+", selection, target)
    assert "area" in message


@pytest.mark.parametrize("way", WAYS)
def test_what_no_named_cut_brings_must_still_stand_in_one_area(way):
    """The normaliser drops only what a named cut brings. An element inside a
    cut that is NOT named still stands apart, and the move is still refused."""
    g = parse_egif(ERASABLE)
    cut = _cut_holding(g, "Q")
    selection = [_edge(g, "P", g.sheet), _edge(g, "Q", cut)]
    for rule in ("ERA", "DC+"):
        assert legal(g, Move(rule, tuple(selection), g.sheet))[0] is False
        _refused(g, way, rule, selection, g.sheet if way == "engine" else None)


# -- the tier-A deiterations the normaliser did not reach -----------------------

def test_a_twin_on_the_sheet_is_deiterated_however_it_is_named():
    """The eight tier-A moves the IT- entry held are deiterations of one of two
    twin cuts standing in the SAME context. Named by the cut alone they were
    refused too, which is why the specification asked for them to be looked at
    (section 4.3): the refusal was not this family's but
    ``it-minus-strictly-enclosing-only``'s — the engine looked for the original
    in strictly enclosing areas only. Item 7 searches the candidate's own
    context, and this test, which held the refusal until then, holds the move
    (``tests/test_deiteration_in_its_own_context.py`` has the rest)."""
    g = parse_egif('~[ *x ] ~[ *y ]')
    cut = sorted(c.id for c in g.Cut)[0]
    selection = [cut] + _inside(g, cut)
    assert legal(g, Move("IT-", tuple(selection)))[0] is True
    for named in (selection, [cut]):
        assert same_graph(_accepted(g, "protocol", "IT-", named), parse_egif('~[ *x ]'))


# -- a consequence in the quotation extension (B-min), which the kernel does not judge --

def _exhibit(inside_a_cut=False):
    """A quotation exhibit — an oval holding ``(white *w)``, quoted by the
    name ``M_law``, with the host edge ``(superseded "M_law")`` — on the
    sheet beside ``(P *x)``, or alone inside one plain cut."""
    from egi_core_dau import SORT_PROPOSITION, Edge, create_cut, create_vertex

    g = parse_egif('~[ (superseded "M_law") ]' if inside_a_cut
                   else '(superseded "M_law") (P *x)')
    name = next(v.id for v in g.V if v.label == "M_law")
    outer = next(iter(c.id for c in g.Cut), None)
    oval = create_cut()
    g = g.with_cut(oval, outer) if inside_a_cut else g.with_cut(oval)
    w = create_vertex()
    g = g.with_vertex_in_context(w, oval.id)
    g = g.with_edge(Edge(id="e_white"), (w.id,), "white", oval.id)
    g = g.with_quotation_binding(name, oval.id, sort_name=SORT_PROPOSITION)
    said = next(e for e, vs in g.nu.items() if name in vs)
    return g, oval.id, name, said, outer


def _performed(g, way, rule, selection, target=None):
    """Applied, whatever the kernel says of it: it abstains on the quotation
    apparatus, which is Arisbe's and not Dau's."""
    h, certificate = certify(g, _act(g, way, rule, selection, target))
    assert certificate.status in (ACCEPTED, dau_kernel.UNJUDGED), certificate.why
    return h


def test_the_protocol_erases_a_whole_exhibit_as_the_engine_s_own_way_does():
    """B-min lets a quotation be erased whole (oval and quoting name together)
    and not otherwise. The engine's own way did that. The protocol could not:
    it hands the rule the selection WITH the contents of its cuts, and the
    quotation guard read those contents as a reach inside the oval — a cut
    named with its contents, misread once more. One reading of a selection
    closes it; nothing about what B-min permits has changed."""
    g, oval, name, said, _ = _exhibit()
    whole = [oval, name, said]
    by_engine = _performed(g, "engine", "ERA", whole)
    by_protocol = _performed(g, "protocol", "ERA", whole)
    assert same_graph(by_protocol, by_engine)
    assert not by_protocol.quotation and set(by_protocol.rel.values()) == {"P"}
    # Named with some of the quoted ink, it is the same exhibit.
    for way in WAYS:
        assert same_graph(_performed(g, way, "ERA", whole + ["e_white"]), by_engine)


@pytest.mark.parametrize("way", WAYS)
def test_a_plain_cut_holding_an_exhibit_is_erased_with_it(way):
    g, _oval, _name, _said, outer = _exhibit(inside_a_cut=True)
    h = _performed(g, way, "ERA", [outer])
    assert not h.Cut and not h.quotation


@pytest.mark.parametrize("way", WAYS)
def test_the_quotation_is_still_opaque_and_still_whole(way):
    """What B-min refuses it still refuses: quoted ink named without its oval,
    and half an exhibit."""
    g, oval, name, said, _ = _exhibit()
    _refused(g, way, "ERA", ["e_white"], oval if way == "engine" else None)
    assert "quoting name" in _refused(g, way, "ERA", [oval])
    assert "quoting name" in _refused(g, way, "ERA", [oval, "e_white"])
    _refused(g, way, "ERA", [name, said])


# -- the gate's correspondence clause ------------------------------------------

def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


@pytest.mark.parametrize("rule", ["ERA", "DC+", "IT+", "IT-"])
def test_what_the_newly_taken_moves_produce_draws_and_reads_back(rule):
    """The gate's correspondence clause (§3.3 of LINEAR_GRAPHICAL_CORRESPONDENCE):
    the result of each rule on a cut named with its contents is laid out by
    ELK, attested and read back."""
    g, cut, target = _case(rule)
    selection = _variants(g, cut)["with everything in it"]
    assert _draws_and_reads_back(_accepted(g, "protocol", rule, selection, target))
