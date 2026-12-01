"""The corpus regeneration of the conformance directive's Phase 4 — the tool
that gives each stored chain step the certificate it earns
(``tools/regenerate_corpus_certificates.py``).

It is run here on a copy, never in place. What it does to a chain recorded
before certificates is held on ``tests/fixtures/corpus_before_certificates``:
eight chains of the corpus frozen as they stood on 2026-11-28, before the
corpus itself was regenerated. The directive asks that ``same_graph`` be
asserted per file before each rewrite; the tool goes further and rewrites no
state file at all, so every state is held byte for byte.

The corpus as it stands is held too: regenerated, it gives the tool nothing
to do.
"""
import hashlib
import json
import shutil
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BEFORE = ROOT / "tests" / "fixtures" / "corpus_before_certificates"
sys.path.insert(0, str(ROOT / "tools"))

import regenerate_corpus_certificates as regen  # noqa: E402
from certificate_record import CERTIFIED, NOT_ASKED, chain_report  # noqa: E402
from tomos_service import recheck_chain  # noqa: E402


def _hashes(root: Path):
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


@pytest.fixture(scope="module")
def old(tmp_path_factory):
    """A copy of the frozen chains, its hashes before, and the plans made on it."""
    root = tmp_path_factory.mktemp("before") / "chains"
    shutil.copytree(BEFORE, root)
    before = _hashes(root)
    return root, before, regen.plan_corpus(root)


def test_the_frozen_chains_are_as_they_were_recorded():
    """The fixture is the old corpus only while nothing regenerates it."""
    for chain_file in sorted(BEFORE.rglob("history/chain.jsonl")):
        for line in chain_file.read_text().splitlines():
            record = json.loads(line)
            assert "certificate" not in record and "rule_version" not in record, chain_file
    assert len(list(BEFORE.rglob("history/chain.jsonl"))) == 8


def test_planning_writes_nothing(old):
    root, before, _plans = old
    assert _hashes(root) == before


def test_what_the_regeneration_does_to_chains_recorded_before_certificates(old):
    """Generated, not narrated. The primitive steps that replay as recorded
    and the neutral acts each gain the certificate of today's replay; the five
    old IT- steps that are not one deiteration — four since R13, ``barbara``'s
    on an outer line since R21 — are re-recorded as DEITERATE_JOINED with
    their expansion (R5's legacy expansion); the six
    derived steps gain the expansion their builder's own transform earns on
    the stored state; ampliative and extension steps are left alone."""
    _root, _before, plans = old
    assert [p.uod_id for p in plans if p.problems] == []
    what = Counter()
    for plan in plans:
        for change in plan.changes:
            what[(change.act_class, change.what.split(",")[0].split(" — ")[0])] += 1
    assert what == {
        ("inferential-primitive", "certificate attached"): 14,
        ("inferential-derived", "re-recorded as DEITERATE_JOINED"): 5,
        ("inferential-derived", "certificate attached"): 6,
        ("neutral", "certificate attached"): 10,
        ("ampliative", "left as it is"): 4,
        ("extension", "left as it is"): 3,
    }
    renamed = sorted((p.uod_id, c.step_id) for p in plans for c in p.changes if c.was != c.now)
    assert renamed == [("barbara", "step-2"),
                       ("beta_converse_mp", "step-1"), ("beta_modus_ponens", "step-1"),
                       ("group_identity", "step-4"), ("group_identity", "step-5")]
    assert all(c.status == "accepted" for p in plans for c in p.changes if c.status)
    derived = {(p.uod_id, c.step_id): c.rules for p in plans for c in p.changes
               if c.act_class == "inferential-derived"}
    join = ["INS_EDGE", "MERGE_VERTICES"]
    # Each split's edge is turned before the deiteration since 2026-11-29: the
    # link an iteration adds runs from the copy (Dau 2008, Def 15.2, p.164).
    one_line = ["SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"]
    two_lines = (["SPLIT_VERTEX"] * 4 + ["ORIENT_IDENTITY"] * 2 + ["IT-"]
                 + ["MERGE_VERTICES"] * 2)
    # A copy on a line from outside (R21): a vertex is added to the ligature
    # for the original, for the copy and for the copy's own twin; the copy goes
    # with its vertex, and the two that are left are merged back.
    outer_line = (["SPLIT_VERTEX"] * 3 + ["ORIENT_IDENTITY", "IT-"]
                  + ["MERGE_VERTICES"] * 2)
    assert derived == {
        ("barbara", "step-1"): ["IT+"] + join,
        ("barbara", "step-2"): outer_line,
        ("beta_converse_mp", "step-1"): two_lines,
        ("beta_modus_ponens", "step-1"): one_line,
        ("episode_discharge", "step-2"): ["DC+", "IT+", "ITERATE_VERTEX", "IT+",
                                          "MERGE_VERTICES", "MERGE_VERTICES", "INS"],
        ("episode_discharge", "step-4"): one_line + ["IT-", "IT-", "DC-",
                                                     "CONSTANT_IDENTITY", "MERGE_VERTICES"],
        ("group_identity", "step-1"): join + ["DC-"],
        ("group_identity", "step-2"): join + ["DC-"],
        ("group_identity", "step-3"): join * 4,
        ("group_identity", "step-4"): two_lines,
        ("group_identity", "step-5"): two_lines,
    }


def test_a_step_that_gains_nothing_keeps_its_line_byte_for_byte(old):
    _root, _before, plans = old
    for plan in plans:
        stored = plan.chain_file.read_text().splitlines()
        assert len(stored) == len(plan.lines)
        left = {c.step_id for c in plan.changes if c.what == "left as it is"}
        for was, now in zip(stored, plan.lines):
            record = json.loads(was)
            if record.get("type") != "step" or record["step_id"] in left:
                assert was == now, (plan.uod_id, record.get("step_id"))


@pytest.fixture(scope="module")
def regenerated(old):
    root, before, plans = old
    written = [str(plan.chain_file.relative_to(root))
               for plan in plans if plan.rewritten and regen.write(plan)]
    return root, before, written


def test_only_chain_files_are_rewritten_and_no_state_is(regenerated):
    root, before, written = regenerated
    after = _hashes(root)
    assert set(after) == set(before)                     # no file added, none removed
    changed = sorted(path for path in after if after[path] != before[path])
    assert changed == sorted(written) and len(written) == 8
    assert all(path.endswith("history/chain.jsonl") for path in changed)


def test_the_regenerated_chains_recheck_and_every_inference_is_certified(regenerated):
    """The kernel alone re-checks each stored certificate on the stored
    states; then nothing stands by replay or by nothing at all."""
    root, _before, _written = regenerated
    tally = Counter()
    for chain_file in sorted(root.rglob("history/chain.jsonl")):
        chain = regen._stored(chain_file)
        recheck_chain(chain)                             # raises on a rejection
        for report in chain_report(chain, replay=False):
            tally[(report.act_class, report.standing)] += 1
    assert tally == {
        ("inferential-primitive", CERTIFIED): 14,
        ("inferential-derived", CERTIFIED): 11,
        ("neutral", CERTIFIED): 10,
        ("ampliative", NOT_ASKED): 4,
        ("extension", NOT_ASKED): 3,
    }


def test_regenerating_twice_changes_nothing(regenerated):
    root, _before, _written = regenerated
    once = _hashes(root)
    again = regen.plan_corpus(root)
    assert [p.uod_id for p in again if p.rewritten or p.problems] == []
    assert _hashes(root) == once


def test_a_chain_whose_step_does_not_reproduce_its_state_is_reported_and_not_written(tmp_path):
    """The replay is held to the stored result. Swap a stored state for
    another and the step that led to it has no certificate; the chain is
    named and its file is left as it was."""
    root = tmp_path / "chains"
    shutil.copytree(BEFORE, root)
    states = root / "beta_modus_ponens" / "history" / "states"
    shutil.copy(states / "s0.egi.json", states / "s2.egi.json")       # the conclusion is not it
    plan = regen.plan_chain(root, "beta_modus_ponens")
    assert plan.problems and any("step-2" in p for p in plan.problems)
    before = plan.chain_file.read_bytes()
    assert regen.write(plan) is False
    assert plan.chain_file.read_bytes() == before


# -- a stored certificate today's kernel rejects --------------------------------
#
# 2026-11-29: the author ruled that Dau's version of 23 January 2008 governs,
# and with it the way iteration's identity link runs (R18, R20). Certificates
# stored under ``rule_version`` 1 hold the 2006 link, and the kernel rejects
# them on re-check. The tool makes each again from the stored states.

OLD_LINK = ROOT / "tests" / "fixtures" / "corpus_before_the_2008_link"


@pytest.fixture(scope="module")
def old_link(tmp_path_factory):
    root = tmp_path_factory.mktemp("old_link") / "chains"
    shutil.copytree(OLD_LINK, root)
    before = _hashes(root)
    return root, before, regen.plan_corpus(root)


def test_the_frozen_chains_hold_certificates_today_s_kernel_rejects():
    from certificate_record import CertificateRejected

    chains = sorted(OLD_LINK.rglob("history/chain.jsonl"))
    assert len(chains) == 4
    for chain_file in chains:
        with pytest.raises(CertificateRejected):
            recheck_chain(regen._stored(chain_file))


def test_a_certificate_the_kernel_no_longer_accepts_is_made_again(old_link):
    """Generated, not narrated: which steps are remade, and that each gains
    the turn of an identity edge (Def 12.14) its old expansion did not have."""
    _root, _before, plans = old_link
    assert [(p.uod_id, p.problems) for p in plans if p.problems] == []
    remade = {(plan.uod_id, change.step_id): change
              for plan in plans for change in plan.changes if change.what != "left as it is"}
    assert sorted(remade) == [
        ("beta_converse_mp", "step-1"), ("beta_modus_ponens", "step-1"),
        ("episode_discharge", "step-2"), ("episode_discharge", "step-4"),
        ("group_identity", "step-4"), ("group_identity", "step-5"),
    ]
    for key, change in remade.items():
        assert change.what == "certificate made again", key
        assert change.status == "accepted", key
    turned = {key for key, change in remade.items() if "ORIENT_IDENTITY" in change.rules}
    assert turned == set(remade) - {("episode_discharge", "step-2")}     # ENTERTAIN iterates; it turns nothing
    assert remade[("beta_modus_ponens", "step-1")].rules == [
        "SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"]


def test_the_remade_chains_recheck_and_their_other_lines_are_untouched(old_link):
    from certificate_record import RULE_VERSION

    root, before, plans = old_link
    stored = {plan.uod_id: plan.chain_file.read_text().splitlines() for plan in plans}
    written = [plan.uod_id for plan in plans if plan.rewritten and regen.write(plan)]
    assert sorted(written) == ["beta_converse_mp", "beta_modus_ponens", "episode_discharge",
                               "group_identity"]
    after = _hashes(root)
    assert sorted(p for p in after if after[p] != before[p]) == sorted(
        f"{uod}/history/chain.jsonl" for uod in written)        # no state file
    for plan in plans:
        recheck_chain(regen._stored(plan.chain_file))            # raises on a rejection
        remade = {c.step_id for c in plan.changes if c.what != "left as it is"}
        for was, now in zip(stored[plan.uod_id], plan.chain_file.read_text().splitlines()):
            record = json.loads(now)
            if record.get("type") == "step" and record["step_id"] in remade:
                assert record["rule_version"] == RULE_VERSION == 4
            else:
                assert was == now
    again = regen.plan_corpus(root)
    assert [p.uod_id for p in again if p.rewritten or p.problems] == []


# -- an old iteration on a line from outside (R21) --------------------------------

def test_an_old_iteration_on_an_outer_line_is_re_recorded_as_the_derived_rule(tmp_path):
    """The corpus holds no such step — its one outer line is ``barbara``'s
    deiteration — so the iteration is built here: a chain recorded before the
    ruling whose IT+ copied ``(R x y)`` onto the line x, standing outside its
    cut, and gave it a copy of y, standing in it. The tool records it again
    as ITERATE_AND_JOIN with the expansion that adds a vertex to the ligature,
    and with ``joins`` empty: the old step joined none of the subgraph's own
    lines, and replayed with the default it would join y."""
    from datetime import datetime, timezone

    from dau_kernel import same_graph
    from egif_parser_dau import parse_egif
    from proof_authoring import replay_step
    from tomos_service import ChainStep, TomosService, TransformationChain
    from universe_of_discourse import UniverseOfDiscourse, UoDCategory, UoDMetadata, UoDType

    g = parse_egif("*x ~[ *y (R x y) ~[ ] ]")
    fused = parse_egif("*x ~[ *y (R x y) ~[ *z (R x z) ] ]")
    edge = next(iter(g.nu))
    inner = next(c.id for c in g.Cut if g.get_context(c.id) != g.sheet)
    step = ChainStep(step_id="step-1", rule_name="IT+", from_state_id="s0", to_state_id="s1",
                     parameters={"rule": "IT+", "selection": [edge], "target_area": inner},
                     timestamp="2026-11-01T00:00:00+00:00")
    when = datetime(2026, 11, 1, tzinfo=timezone.utc)
    uod = UniverseOfDiscourse(
        metadata=UoDMetadata(uod_id="outer_line", uod_type=UoDType.HISTORICAL,
                             name="outer_line", description="an iteration before R21",
                             category=UoDCategory.THEOREM_PROOF, created=when,
                             last_modified=when),
        current_egi=fused)
    root = tmp_path / "tomos"
    TomosService(root).save_uod_with_chain(
        uod, TransformationChain("s0", [step], {"s0": g, "s1": fused}))

    (plan,) = regen.plan_corpus(root)
    assert plan.problems == []
    (change,) = plan.changes
    assert (change.was, change.now) == ("IT+", "ITERATE_AND_JOIN")
    assert change.what == "re-recorded as ITERATE_AND_JOIN, certificate attached"
    assert change.rules == ["SPLIT_VERTEX", "ITERATE_VERTEX", "IT+"] + ["MERGE_VERTICES"] * 3
    assert regen.write(plan)
    stored = regen._stored(plan.chain_file)
    recheck_chain(stored)                                    # raises on a rejection
    (now,) = stored.steps
    assert now.rule_name == "ITERATE_AND_JOIN" and now.parameters["joins"] == []
    assert same_graph(replay_step(stored.states["s0"], now.parameters), stored.states["s1"])
    joined = {k: v for k, v in now.parameters.items() if k != "joins"}
    assert not same_graph(replay_step(stored.states["s0"], joined), stored.states["s1"])
    assert [p.uod_id for p in regen.plan_corpus(root) if p.rewritten or p.problems] == []


# -- the corpus as it stands ----------------------------------------------------

def test_the_corpus_gives_the_tool_nothing_to_do():
    """The corpus was regenerated on 2026-11-28. Planned again it has no
    problem and no line to rewrite — and a chain added to the corpus without
    its certificates fails here, by name."""
    plans = regen.plan_corpus(ROOT / "tomos")
    assert len(plans) == 35
    assert [(p.uod_id, p.problems) for p in plans if p.problems] == []
    assert [p.uod_id for p in plans if p.rewritten] == []
