"""A double cut goes where its subject is — worked cases.

The hand-built complement to the enumerated calculus suite for the conformance
arc's Phase 3, item 5. Dau Def 15.2 (p.162, 164) inserts a double cut in the context
whose contents it encloses. Until 2026-11-27 the protocol's DC+ took a subject
and a spot, and when the spot was not the subject's own area it ignored the
spot and applied the move in the subject's area: sound, but not the move that
was named. The first test is the hand reproduction of the ledger entry the
change retired, ``dc-plus-ignores-target``.

The same protocol dropped a step it had itself found invalid — a subject
standing in two areas, an element or an area that does not exist — and went on
with what was left: an empty double cut at the spot, or the whole sheet
wrapped. A step that is given and invalid now refuses the move.

What is kept (the author's ruling R4): with neither subject nor spot DC+ wraps
the whole sheet, and the recorded step names what it enclosed.
"""
import pytest

import dau_kernel
from calculus_certify import Act, certify, engine_apply
from dau_kernel import ACCEPTED
from egif_parser_dau import parse_egif
from rule_interaction import advance_interaction, apply_interaction, begin_interaction

TEXT = '(P "a") ~[ (Q "b") ]'


def _graph():
    g = parse_egif(TEXT)
    cut = next(c.id for c in g.Cut)
    p = next(e for e in g.nu if g.rel[e] == "P")
    q = next(e for e in g.nu if g.rel[e] == "Q")
    return g, cut, p, q


def _accepted(g, selection=(), target=None):
    h, certificate = certify(g, Act("protocol", "DC+", tuple(selection), target))
    assert certificate.status == ACCEPTED, certificate.why
    return h, certificate


def _walk(g, subject, spot=...):
    """The protocol's own steps, as the workshop route walks them: every step
    is advanced whatever the one before it answered."""
    state = begin_interaction("DC+", g)
    first = advance_interaction(state, subject)
    second = None if spot is ... else advance_interaction(state, spot)
    return first, second, apply_interaction(state)


def test_a_spot_that_is_not_the_subject_s_area_is_refused():
    """Def 15.2 (p.162, 164): the double cut is inserted in the context whose
    contents it encloses. A subject on the sheet with a cut as its spot, and
    a subject in the cut with the sheet as its spot, name no such move."""
    g, cut, p, q = _graph()
    for subject, spot in (([p], cut), ([q], g.sheet)):
        assert dau_kernel.legal(g, dau_kernel.Move("DC+", tuple(subject), spot))[0] is False
        with pytest.raises(AssertionError) as refusal:
            certify(g, Act("protocol", "DC+", tuple(subject), spot))
        assert "not the area of the selected elements" in str(refusal.value)
        assert "Def 15.2" in str(refusal.value)


def test_the_refusal_is_the_spot_step_s_and_says_what_to_do():
    g, cut, p, _q = _graph()
    subject, spot, result = _walk(g, [p], cut)
    assert subject.valid and not spot.valid
    assert g.sheet in spot.message and cut in spot.message
    assert not result.success and result.result_egi is None


def test_both_ways_in_now_agree_on_a_mismatched_spot():
    """Until 2026-11-27 the protocol applied this move (in the subject's own
    area) and the engine refused it — finding 1 of the map of paths."""
    g, cut, p, _q = _graph()
    with pytest.raises(AssertionError):
        certify(g, Act("protocol", "DC+", (p,), cut))
    result, certificate = engine_apply("DC+", g, cut, frozenset({p}))
    assert not result.success and certificate is None


def test_a_spot_that_is_the_subject_s_area_changes_nothing():
    g, cut, p, q = _graph()
    for subject, area in (([p], g.sheet), ([q], cut)):
        with_spot, _ = _accepted(g, subject, area)
        without, _ = _accepted(g, subject)
        assert dau_kernel.same_graph(with_spot, without)
        assert len(with_spot.Cut) == len(g.Cut) + 2


def test_a_spot_alone_is_an_empty_double_cut_there():
    g, cut, _p, _q = _graph()
    for area in (g.sheet, cut):
        h, _ = _accepted(g, (), area)
        new = {c.id for c in h.Cut} - {c.id for c in g.Cut}
        outer = next(c for c in new if c in h.area[area])
        (inner,) = h.area[outer]
        assert inner in new and h.area[inner] == frozenset()
        assert h.area[area] - {outer} == g.area[area]      # nothing was moved


@pytest.mark.parametrize("subject", ["two areas", "unknown element"])
@pytest.mark.parametrize("spot", ["no spot step", "no spot", "the cut"])
def test_an_invalid_subject_is_refused_and_not_replaced_by_another_move(subject, spot):
    """Until 2026-11-27 a subject the protocol had found invalid was dropped,
    and the move became whatever was left: an empty double cut at the spot,
    or — with no spot — the whole sheet wrapped."""
    g, cut, p, q = _graph()
    chosen = [p, q] if subject == "two areas" else ["no-such-element"]
    where = {"no spot step": ..., "no spot": None, "the cut": cut}[spot]
    first, _second, result = _walk(g, chosen, where)
    assert not first.valid
    assert not result.success and result.result_egi is None
    assert "select" in result.message


def test_an_invalid_spot_is_refused_and_not_replaced_by_another_move():
    g, _cut, p, _q = _graph()
    first, second, result = _walk(g, [p], "no-such-area")
    assert first.valid and not second.valid
    assert not result.success and "select_area" in result.message


def test_with_no_argument_the_whole_sheet_is_wrapped_and_the_certificate_names_it():
    """R4, ruled 2026-11-25: keep the whole-sheet convenience, recording the
    enclosed selection."""
    g, _cut, _p, _q = _graph()
    h, certificate = _accepted(g)
    (outer,) = h.area[h.sheet]
    (inner,) = h.area[outer]
    assert h.area[inner] == g.area[g.sheet]
    step = certificate.steps[0]
    assert (step.rule, step.target) == ("DC+", g.sheet)
    assert set(step.selection) == set(g.area[g.sheet])


def test_a_chain_step_recorded_for_the_default_names_what_it_enclosed():
    """The recorded step, not only the certificate (R4). A step that names its
    subject or its spot records those and needs nothing more."""
    from proof_authoring import ProofChain

    g, cut, p, _q = _graph()
    chain = ProofChain(g).apply("DC+").to_chain()
    assert chain.steps[0].parameters["enclosed_elements"] == sorted(g.area[g.sheet])

    blank = ProofChain(parse_egif("")).apply("DC+").to_chain()
    assert blank.steps[0].parameters["enclosed_elements"] == []

    named = ProofChain(g).apply("DC+", select=[p]).to_chain()
    assert "enclosed_elements" not in named.steps[0].parameters
    spotted = ProofChain(g).apply("DC+", into=cut).to_chain()
    assert "enclosed_elements" not in spotted.steps[0].parameters


def test_a_recorded_default_step_replays_to_its_state():
    from proof_authoring import ProofChain, replay_step

    g, _cut, _p, _q = _graph()
    chain = ProofChain(g).apply("DC+").to_chain()
    step = chain.steps[0]
    replayed = replay_step(chain.states[step.from_state_id], step.parameters)
    assert dau_kernel.same_graph(replayed, chain.states[step.to_state_id])


def _draws_and_reads_back(egi) -> bool:
    from correspondence_attestation import attest_correspondence
    from eg_reader import read_drawing, reading_matches_egi
    from elk_layout_engine import ELKLayoutEngine
    from style_loader import load_default_style

    dto = ELKLayoutEngine().generate_layout(egi, load_default_style())
    attest_correspondence(egi, dto)                       # raises on a violation
    return reading_matches_egi(read_drawing(dto), egi, ordered=False)


def test_what_a_double_cut_insertion_produces_draws_and_reads_back():
    """The gate's correspondence clause (§3.3 of LINEAR_GRAPHICAL_CORRESPONDENCE):
    each form DC+ still performs is laid out by ELK, attested and read back."""
    g, cut, p, q = _graph()
    for subject, spot in (([p], None), ([q], cut), ((), cut), ((), g.sheet), ((), None)):
        h, _ = _accepted(g, subject, spot)
        assert _draws_and_reads_back(h)
