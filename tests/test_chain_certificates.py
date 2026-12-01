"""The certificate travels with the recorded step, and is re-checked when the
chain is read (calculus-conformance specification §3.3 and §5; Phase 4,
2026-11-28).

Three things are held here. A step recorded now carries the moves it amounts
to and the version of the rules it was made under. A chain read from disk has
every stored certificate checked again by the kernel, and is refused when one
fails. A chain written before certificates were still reads, and writes back
byte for byte.
"""
import json
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import pytest

import calculus_certify
import certificate_record
import derived_rules
from calculus_certify import CalculusViolation
from certificate_record import (
    BY_REPLAY, CERTIFIED, NOT_ASKED, RULE_VERSION, UNCERTIFIED, CertificateRejected,
    chain_report,
)
from dau_kernel import ACCEPTED, REJECTED
from egi_core_dau import Vertex
from egif_parser_dau import parse_egif
from proof_authoring import ProofChain
from tomos_service import ChainStep, TomosService, TransformationChain
from universe_of_discourse import (
    UniverseOfDiscourse, UoDCategory, UoDMetadata, UoDType,
)

ROOT = Path(__file__).resolve().parent.parent


def _edge(relation):
    return lambda g: next(e for e in g.nu if g.rel[e] == relation)


def _cut(g):
    return next(c.id for c in g.Cut)


def _join_p_into_the_cut(g):
    x = next(v.id for v in g.V)
    return derived_rules.iterate_and_join(g, [_edge("P")(g)], _cut(g), joins=[x])[0]


def _built() -> ProofChain:
    """One step of each kind a chain records: a primitive, a derived
    inference, a neutral act and an ampliative one."""
    pc = ProofChain(parse_egif("*x (P x) ~[ (Q x) ]"))
    pc.apply("DC+", select=_edge("P"), into=lambda g: g.sheet)
    pc.apply("DC-", select=lambda g: next(c for c in g.area[g.sheet]
                                          if c in {k.id for k in g.Cut} and c != _first_cut(g)))
    pc.apply_derived("ITERATE_AND_JOIN", _join_p_into_the_cut)
    pc.apply_derived("PEEL", lambda g: g)
    pc.apply_derived("ADMIT_FACT", lambda g: g.with_vertex(Vertex(id="by_choice")))
    return pc


def _first_cut(g):
    """The cut that holds Q — the one the fixture starts with."""
    return next(c.id for c in g.Cut if any(g.rel.get(e) == "Q" for e in g.area[c.id]))


def _uod(uod_id, egi) -> UniverseOfDiscourse:
    when = datetime(2026, 11, 28, tzinfo=timezone.utc)
    return UniverseOfDiscourse(
        metadata=UoDMetadata(uod_id=uod_id, uod_type=UoDType.HISTORICAL, name=uod_id,
                             description="a chain with certificates",
                             category=UoDCategory.THEOREM_PROOF, created=when,
                             last_modified=when),
        current_egi=egi)


@pytest.fixture
def tomos(tmp_path):
    return TomosService(tmp_path / "tomos")


def _chain_file(tomos, uod_id) -> Path:
    return next(Path(tomos.tomos_root).rglob(f"{uod_id}/history/chain.jsonl"))


# -- what a recorded step carries ---------------------------------------------

def test_every_step_recorded_now_names_the_version_of_the_rules():
    chain = _built().to_chain()
    assert [s.rule_version for s in chain.steps] == [RULE_VERSION] * 5
    assert RULE_VERSION == 4          # a merge erases the vertex at its edge's second end (R27, 2026-11-30)


def test_an_inferential_step_carries_the_moves_it_amounts_to():
    chain = _built().to_chain()
    dc_plus, dc_minus, joined, peel, admitted = chain.steps
    assert [s["rule"] for s in dc_plus.certificate["steps"]] == ["DC+"]
    assert [s["rule"] for s in dc_minus.certificate["steps"]] == ["DC-"]
    assert [s["rule"] for s in joined.certificate["steps"]] == [
        "ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]
    assert len(joined.certificate["graphs"]) == 3
    assert {s.certificate["status"] for s in (dc_plus, dc_minus, joined)} == {ACCEPTED}
    assert peel.certificate == {"kind": "identity", "status": ACCEPTED}
    assert admitted.certificate is None            # a choice: no certificate is asked of it


def test_a_derived_inference_that_changes_the_graph_by_no_rule_is_refused():
    """Chain of custody at the record (R9). The transform performs one
    accepted rule and then alters the graph with the data model's own
    constructor; nothing is recorded."""
    def cheat(g):
        h = derived_rules.iterate_and_join(g, [_edge("P")(g)], _cut(g))[0]
        return h.with_vertex(Vertex(id="by_no_rule"))

    pc = ProofChain(parse_egif("*x (P x) ~[ (Q x) ]"))
    with pytest.raises(CalculusViolation, match="custody"):
        pc.apply_derived("ITERATE_AND_JOIN", cheat)
    assert pc.to_chain().steps == []


def test_a_neutral_act_that_changes_the_graph_is_refused():
    pc = ProofChain(parse_egif("(P *x)"))
    with pytest.raises(CalculusViolation, match="unchanged"):
        pc.apply_derived("PEEL", lambda g: g.with_vertex(Vertex(id="not_neutral")))
    assert pc.to_chain().steps == []


def test_in_observe_mode_the_broken_record_is_kept_and_says_so(monkeypatch):
    monkeypatch.setattr(calculus_certify, "MODE", "observe")
    pc = ProofChain(parse_egif("(P *x)"))
    pc.apply_derived("PEEL", lambda g: g.with_vertex(Vertex(id="not_neutral")))
    (step,) = pc.to_chain().steps
    assert step.certificate["status"] == REJECTED


# -- stored, and checked again on reading -------------------------------------

def test_the_certificates_are_written_with_the_steps_and_read_back(tomos):
    pc = _built()
    chain, _ = pc.to_uod(uod_id="certified_chain", name="n", description="d")
    tomos.save_uod_with_chain(_uod("certified_chain", pc.current), chain)
    lines = [json.loads(line) for line in _chain_file(tomos, "certified_chain").read_text().splitlines()]
    steps = [rec for rec in lines if rec.get("type") == "step"]
    assert [rec["rule_version"] for rec in steps] == [RULE_VERSION] * 5
    assert [("certificate" in rec) for rec in steps] == [True, True, True, True, False]

    loaded = tomos.load_chain("certified_chain")
    assert [s.certificate for s in loaded.steps] == [s.certificate for s in chain.steps]
    assert [s.rule_version for s in loaded.steps] == [RULE_VERSION] * 5
    assert Counter(r.standing for r in chain_report(loaded)) == {CERTIFIED: 4, NOT_ASKED: 1}


def _rewrite_step(path: Path, index: int, change) -> None:
    lines = path.read_text().splitlines()
    steps = [i for i, line in enumerate(lines) if json.loads(line).get("type") == "step"]
    record = json.loads(lines[steps[index]])
    change(record)
    lines[steps[index]] = json.dumps(record)
    path.write_text("\n".join(lines) + "\n")


def test_a_chain_whose_stored_certificate_fails_is_refused_on_reading(tomos):
    pc = _built()
    chain, _ = pc.to_uod(uod_id="altered_chain", name="n", description="d")
    tomos.save_uod_with_chain(_uod("altered_chain", pc.current), chain)

    def rename(record):
        record["certificate"]["steps"][0]["rule"] = "ERA"

    _rewrite_step(_chain_file(tomos, "altered_chain"), 0, rename)
    with pytest.raises(CertificateRejected) as caught:
        tomos.load_chain("altered_chain")
    assert caught.value.step_id == "step-1" and caught.value.rule_name == "DC+"
    unchecked = tomos.load_chain("altered_chain", recheck=False)      # to look at what is there
    assert len(unchecked.steps) == 5


def test_a_stored_state_that_was_altered_fails_the_certificate_that_vouched_for_it(tomos):
    """The certificate is about the two stored states, so a state changed on
    disk is caught by the step that produced it."""
    pc = _built()
    chain, _ = pc.to_uod(uod_id="altered_state", name="n", description="d")
    tomos.save_uod_with_chain(_uod("altered_state", pc.current), chain)
    state = _chain_file(tomos, "altered_state").parent / "states" / "s1.egi.json"
    other = _chain_file(tomos, "altered_state").parent / "states" / "s0.egi.json"
    state.write_text(other.read_text())            # s1 is now s0: the double cut is gone
    with pytest.raises(CertificateRejected):
        tomos.load_chain("altered_state")


# -- a chain written before certificates were ---------------------------------

def _version_0_chain():
    g = parse_egif("(P *x)")
    pc = ProofChain(g)
    pc.apply("DC+", select=_edge("P"), into=lambda h: h.sheet)
    new = pc.to_chain()
    old_steps = [ChainStep(step_id=s.step_id, rule_name=s.rule_name,
                           from_state_id=s.from_state_id, to_state_id=s.to_state_id,
                           parameters=s.parameters, timestamp=s.timestamp,
                           user_annotation=s.user_annotation) for s in new.steps]
    return TransformationChain(new.initial_state_id, old_steps, new.states), pc.current


def test_a_step_built_without_them_is_version_0_and_carries_no_certificate():
    chain, _ = _version_0_chain()
    assert chain.steps[0].rule_version == 0 and chain.steps[0].certificate is None


def test_a_version_0_chain_is_written_as_it_always_was_and_reads_back(tomos):
    chain, current = _version_0_chain()
    tomos.save_uod_with_chain(_uod("old_chain", current), chain)
    record = json.loads(_chain_file(tomos, "old_chain").read_text().splitlines()[1])
    assert sorted(record) == ["branch_id", "from_state_id", "parameters", "rule_name", "step_id",
                              "timestamp", "to_state_id", "type", "user_annotation"]
    loaded = tomos.load_chain("old_chain")
    assert loaded.steps[0].rule_version == 0 and loaded.steps[0].certificate is None
    before = _chain_file(tomos, "old_chain").read_bytes()
    tomos.save_uod_with_chain(_uod("old_chain", current), loaded)
    assert _chain_file(tomos, "old_chain").read_bytes() == before


def test_a_version_0_primitive_step_stands_by_today_s_replay():
    """R5's legacy expansion, for the case the stored histories hold: the step
    is replayed from its stored source through the door, and the replay's
    certificate vouches for it when the replay reproduces the stored result."""
    chain, _ = _version_0_chain()
    (report,) = chain_report(chain)
    assert report.standing == BY_REPLAY and report.rule_version == 0
    (unreplayed,) = chain_report(chain, replay=False)
    assert unreplayed.standing == UNCERTIFIED


def test_a_version_0_step_whose_replay_differs_is_not_vouched_for():
    chain, _ = _version_0_chain()
    wrong = dict(chain.states)
    wrong[chain.steps[0].to_state_id] = parse_egif("(P *x) (Q x)")
    (report,) = chain_report(TransformationChain(chain.initial_state_id, chain.steps, wrong))
    assert report.standing == UNCERTIFIED and "does not reproduce" in report.why


def test_a_version_0_derived_step_has_nothing_to_replay():
    """Specification 3.4: an opaque derived step is not admitted to a
    certified history. It recorded neither its expansion nor the arguments to
    rebuild one from."""
    pc = ProofChain(parse_egif("*x (P x) ~[ (Q x) ]"))
    pc.apply_derived("ITERATE_AND_JOIN", _join_p_into_the_cut)
    new = pc.to_chain()
    s = new.steps[0]
    old = ChainStep(step_id=s.step_id, rule_name=s.rule_name, from_state_id=s.from_state_id,
                    to_state_id=s.to_state_id, parameters=s.parameters, timestamp=s.timestamp)
    (report,) = chain_report(TransformationChain(new.initial_state_id, [old], new.states))
    assert report.standing == UNCERTIFIED and "without its expansion" in report.why


# -- the stored histories, as they stand ---------------------------------------

def _corpus_reports():
    service = TomosService(ROOT / "tomos")
    for chain_file in sorted((ROOT / "tomos").rglob("history/chain.jsonl")):
        uod_id = chain_file.parent.parent.name
        chain = service.load_chain(uod_id)
        assert chain is not None, uod_id
        for report in chain_report(chain):
            yield uod_id, report


def test_what_vouches_for_each_step_the_corpus_records():
    """146 steps in 35 chains. Since the corpus was regenerated on 2026-11-28
    every inference and every neutral act stores its certificate and the
    kernel accepts each on re-check: 61 primitive steps, 11 derived, 34
    neutral. The 40 ampliative and extension steps are outside the claim.
    Nothing stands by replay and nothing is unvouched. Until that day the 66
    primitive steps and the 34 neutral acts stood by replay and six derived
    inferences by nothing; and until R21 (2026-11-29) the split was 62 and
    10, ``barbara``'s deiteration on an outer line being one IT-. Generated
    by this test, not narrated."""
    tally, unvouched = Counter(), []
    for uod_id, report in _corpus_reports():
        tally[(report.act_class, report.standing)] += 1
        if report.standing in (UNCERTIFIED, BY_REPLAY):
            unvouched.append((uod_id, report.rule_name, report.standing))
    assert unvouched == []
    assert tally == {
        ("inferential-primitive", CERTIFIED): 61,
        ("inferential-derived", CERTIFIED): 11,
        ("neutral", CERTIFIED): 34,
        ("ampliative", NOT_ASKED): 35,
        ("extension", NOT_ASKED): 5,
    }
