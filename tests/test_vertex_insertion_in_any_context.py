"""Inserting a vertex, in any context — worked cases.

The hand-built complement to the enumerated calculus suite for the conformance
arc's Phase 3, item 8. Dau Def 15.2 (p.164): "An isolated vertex may be
inserted in arbitrary contexts"; formally (p.166), G is derived from G0 "by
inserting the isolated vertex v" for a vertex v with E_v = ∅ and κ(v) = ⊤, with
no condition on ctx(v). Erasing it is the same rule read the other way, and
both are equivalences: a heavy dot alone says that something exists, which
every structure satisfies (Dau's universes are non-empty).

Until 2026-11-27 the engine's only way to insert a vertex, ``HEAVY_DOT``,
refused every positive context, the sheet included — the ledger entry
``heavy-dot-negative-only``, reproduced by hand in the first test. It also gave
every vertex it inserted the one id ``heavy_dot_vertex``, so a second
insertion into the same area reported success and added nothing.

Each case goes through the door, so the kernel judges what the engine did.
"""
import pytest

import dau_kernel
import tarski
from calculus_certify import Act, EngineRefusal, certify, name_move
from dau_kernel import ACCEPTED, Move, legal, same_graph
from egif_parser_dau import parse_egif


def _insert(g, area):
    h, certificate = certify(g, Act("engine", "HEAVY_DOT", (), area))
    assert certificate.status == ACCEPTED, certificate.why
    assert [step.rule for step in certificate.steps] == ["VERTEX_INS"]
    return h


def _refused(g, area) -> str:
    with pytest.raises(EngineRefusal) as refusal:
        certify(g, Act("engine", "HEAVY_DOT", (), area))
    return str(refusal.value)


def _new_vertices(g, h):
    return {v.id for v in h.V} - {v.id for v in g.V}


def _equivalent(g, h) -> bool:
    relations, constants = tarski.vocabulary(g, h)
    for size in (1, 2):
        structures, _ = tarski.universe(relations, constants, size, cap=12, sample_n=64, seed=1)
        if tarski.model_set(g, structures) != tarski.model_set(h, structures):
            return False
    return True


def _areas(g):
    """The sheet, the cut on it, and the cut inside that: depths 0, 1, 2."""
    outer = next(c.id for c in g.Cut if g.get_context(c.id) == g.sheet)
    inner = next(c.id for c in g.Cut if g.get_context(c.id) == outer)
    return {"the sheet": g.sheet, "a negative cut": outer, "a positive cut": inner}


NESTED = "(R *z) ~[ (P *x) ~[ (Q x) ] ]"


# -- any context (Def 15.2, p.164, 166) ----------------------------------------

def test_a_vertex_is_inserted_on_the_sheet():
    """The hand reproduction of ``heavy-dot-negative-only``: refused with
    "only allowed in negatively-enclosed areas" until 2026-11-27, though the
    kernel found the move legal."""
    g = parse_egif("(P *x)")
    assert legal(g, Move("VERTEX_INS", (), g.sheet))[0] is True
    h = _insert(g, g.sheet)
    (dot,) = _new_vertices(g, h)
    assert h.get_context(dot) == g.sheet
    assert not dau_kernel.edges_on(h, dot)
    assert same_graph(h, parse_egif("(P *x) [*y]"))


@pytest.mark.parametrize("where", ["the sheet", "a negative cut", "a positive cut"])
def test_a_vertex_is_inserted_wherever_it_is_asked_for(where):
    g = parse_egif(NESTED)
    area = _areas(g)[where]
    h = _insert(g, area)
    (dot,) = _new_vertices(g, h)
    vertex = next(v for v in h.V if v.id == dot)
    assert vertex.is_generic and vertex.label is None
    assert h.get_context(dot) == area and not dau_kernel.edges_on(h, dot)
    # Nothing else moved: without the dot it is the graph it was.
    assert same_graph(h.without_element(dot), g)


@pytest.mark.parametrize("where", ["the sheet", "a negative cut", "a positive cut"])
def test_inserting_a_vertex_is_an_equivalence_wherever_it_stands(where):
    """Not an insertion in Dau's one-way sense (INS, negative contexts only):
    the heavy dot adds no content, so the rule holds in both directions."""
    g = parse_egif(NESTED)
    assert _equivalent(g, _insert(g, _areas(g)[where]))


def test_erasing_the_vertex_undoes_the_insertion():
    g = parse_egif(NESTED)
    for area in _areas(g).values():
        h = _insert(g, area)
        (dot,) = _new_vertices(g, h)
        back, certificate = certify(h, Act("engine", "VERTEX_ERA", (dot,)))
        assert certificate.status == ACCEPTED, certificate.why
        assert same_graph(back, g)


# -- one move, one vertex -------------------------------------------------------

def test_inserting_twice_adds_two_vertices():
    """Every inserted vertex used to be ``heavy_dot_vertex``: a second
    insertion into the same area reported success and returned the graph it
    was given, which the kernel rejects as an insertion. The id is minted
    from the graph now."""
    g = parse_egif("~[ (P *x) ]")
    cut = next(iter(g.Cut)).id
    once = _insert(g, cut)
    twice = _insert(once, cut)
    assert len(_new_vertices(g, twice)) == 2
    assert same_graph(twice, parse_egif("~[ (P *x) [*y] [*z] ]"))


def test_a_second_vertex_goes_into_another_area():
    """With one id for every dot, a second insertion into another area was
    refused by the core — "Areas of … must be disjoint" — because it asked for
    one vertex in two areas."""
    g = parse_egif("~[ (P *x) ]")
    cut = next(iter(g.Cut)).id
    both = _insert(_insert(g, cut), g.sheet)
    assert same_graph(both, parse_egif("[*w] ~[ (P *x) [*y] ]"))


def test_the_same_move_on_the_same_graph_mints_the_same_id():
    g = parse_egif("~[ (P *x) ]")
    cut = next(iter(g.Cut)).id
    assert _new_vertices(g, _insert(g, cut)) == _new_vertices(g, _insert(g, cut))


# -- what is still refused -------------------------------------------------------

def test_an_area_the_graph_does_not_have_is_refused():
    g = parse_egif("(P *x)")
    assert "does not exist" in _refused(g, "no_such_area")


def test_nothing_is_inserted_into_a_quotation():
    """B-min, Arisbe's extension and not Dau's: quoted ink is mentioned, not
    used, and no rule works inside the oval — at any depth, whatever its
    polarity. The polarity test used to refuse the positive areas in there
    before the quotation guard was asked."""
    from egi_core_dau import create_cut
    from test_cut_named_with_its_contents import _exhibit

    g, oval, _name, _said, _outer = _exhibit()
    assert "quotation" in _refused(g, oval).lower()
    deeper = create_cut()
    g = g.with_cut(deeper, oval)
    assert "quotation" in _refused(g, deeper.id).lower()
    assert _new_vertices(g, _insert(g, g.sheet))       # beside the exhibit it goes


# -- naming ----------------------------------------------------------------------

def test_the_certificate_names_dau_s_rule():
    g = parse_egif("(P *x)")
    assert name_move(g, "HEAVY_DOT", (), g.sheet) == Move("VERTEX_INS", (), g.sheet)


# -- the drawing keeps up (the correspondence check, §3.3) ----------------------

def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


def test_what_the_rule_produces_draws_and_reads_back():
    """The gate's correspondence clause. A heavy dot standing in a positive
    area beside other ink is a shape the engine could not make until now."""
    g = parse_egif(NESTED)
    areas = _areas(g)
    for where, area in areas.items():
        assert _draws_and_reads_back(_insert(g, area)), where
    two = _insert(_insert(g, g.sheet), g.sheet)
    assert _draws_and_reads_back(two), "two dots on the sheet"
    scroll = parse_egif("~[ ~[ ] ]")
    inner = _areas(scroll)["a positive cut"]
    assert _draws_and_reads_back(_insert(scroll, inner)), "a dot in an empty inner cut"
