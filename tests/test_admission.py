"""The test-admission gate — clause 1: can this test fail?

The author's principle (2026-09-19): admission to the canonical corpus is gated,
and residence in a UoD means passing a formal Dau threshold. A work in progress
that is not yet well-formed belongs in Ergasterion. A graph that *loses* the EPG
may still teach the shape of a mistake. A graph once accepted and since falsified
has its own status in the history of a UoD. What the principle forbids is ink
sitting in the canonical corpus that never passed the gate.

"In our provision of exemplars, they must pass this gate. Our testing of
candidates and code must also pass a similar gate."

A test that **cannot fail** has passed no gate at all — and it is counted in
every "N passing" figure the project quotes. When this gate was first run it
found **72** such tests, 10 of them inside the 152-test core suite that
``tools/quality_gate_system.py`` runs and that CLAUDE.md says "must always pass";
nine of those ten are the whole of ``test_chapter15_formal_calculus.py``, the
file named for the chapter that defines the six transformation rules.

The gate's three clauses, mirroring the threshold:

1. **It can fail.** Measured here, mechanically, by ``admission_scan``.
2. **It is reached.** A check that skips on every parameter measures nothing.
   Enforced where the parametrization lives — see
   ``test_corpus_polarity_discipline.test_every_recorded_act_is_reachable_by_this_gate``.
3. **It measures what it claims.** A reading task, not a scan (the re-emission
   shape: a weaker check counted toward a stronger claim). Tracked in
   ``tasks/todo.md``.

**Ledger semantics, deliberately the same as ``tests/calculus_ledger.json``** —
the idiom this project already trusts. A newly inadmissible test fails as **new**.
A repaired one fails with **"shrink this entry"**, so a fix cannot land silently
and a stale entry cannot linger. Nothing is ever deleted from the ledger to make
the suite green; an entry leaves only by being *earned* out.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

from admission_scan import (
    LEDGER_PATH,
    Inadmissible,
    all_test_ids,
    new_against_ledger,
    removed_against_ledger,
    repaired_against_ledger,
    scan_suite,
)


def _ledger() -> dict:
    return json.loads(LEDGER_PATH.read_text(encoding="utf-8"))


def test_no_new_test_that_cannot_fail():
    """A test that cannot fail may not enter the suite unrecorded.

    This is the standing half of the gate. It does not demand that the existing
    debt be paid today; it demands that the debt stop growing.
    """
    ledger = _ledger()["entries"]
    found = {f.test_id: f for f in scan_suite()}
    new = new_against_ledger(found, ledger)
    assert not new, (
        f"{len(new)} test(s) that CANNOT FAIL entered the suite:\n  "
        + "\n  ".join(f"{t}  ({found[t].path}:{found[t].lineno}) — {found[t].reason}"
                      for t in new)
        + "\n\nA test that cannot fail has passed no gate. Give it a real "
          "assertion, or record it in tests/admission_ledger.json with a written "
          "reason and a status.")


def test_a_repaired_test_is_read_off_the_ledger():
    """A ledger entry that now CAN fail must be removed — 'shrink this entry'.

    Without this, a repair reads as no change at all, and the ledger drifts into
    a list of things that used to be true. It is the exact discipline
    `calculus_ledger.json` enforces, and the reason this arc could prove its
    fixes rather than assert them.
    """
    ledger = _ledger()["entries"]
    found = {f.test_id: f for f in scan_suite()}
    repaired = repaired_against_ledger(found, ledger, all_test_ids())
    assert not repaired, (
        f"{len(repaired)} ledgered test(s) can now fail — shrink this entry:\n  "
        + "\n  ".join(repaired)
        + "\n\nRemove them from tests/admission_ledger.json and update its "
          "_counts. A repair must show up as a change.")


def test_a_ledgered_test_is_never_quietly_deleted():
    """An entry leaves the ledger by being *earned* out, never by deletion.

    The author's ruling on the 62 `validation-theatre` entries is that they keep
    their value as **an exhibit of the shape** — a worked example of a test that
    cannot fail, which is why the ledger is the right place for them rather than
    a delete commit. That ruling had no enforcement: until 2026-09-21 the shrink
    half above reported `set(ledger) - set(found)`, and a deleted test is not
    found either, so **deleting the exhibit read as repairing it**. The one
    disposal the principle forbids was the one that looked like success.

    Separating them costs a presence oracle (`all_test_ids`) and makes the two
    outcomes say different things.
    """
    ledger = _ledger()["entries"]
    removed = removed_against_ledger(ledger, all_test_ids())
    assert not removed, (
        f"{len(removed)} ledgered test(s) are no longer in the suite at all:\n  "
        + "\n  ".join(removed)
        + "\n\nThese were kept deliberately, as exhibits of a test that cannot "
          "fail. If removing one is genuinely right, say so in the commit and "
          "drop its ledger entry in the same change — do not let a deletion "
          "arrive looking like a repair.")


def test_the_ledger_counts_match_its_entries():
    """The headline numbers are derived, never narrated.

    Standing rule 4 of this project: "A narrated number is generated or asserted.
    A figure that lives only in prose is a figure nobody is keeping."
    """
    doc = _ledger()
    entries, counts = doc["entries"], doc["_counts"]
    assert counts["total"] == len(entries)
    for status in ("in_the_core_gate", "validation_theatre", "unclassified"):
        actual = sum(1 for v in entries.values()
                     if v["status"] == status.replace("_", "-"))
        assert counts[status] == actual, (
            f"_counts.{status} says {counts[status]}, entries say {actual}")


def test_every_ledger_entry_carries_a_written_reason():
    """A flag is not a reason. An entry says which shape it is and what it is for.

    The statuses are the author's own taxonomy: `in-the-core-gate` (a non-test
    certifying the calculus — the thing the principle most forbids),
    `validation-theatre` (keeps value as an exhibit of the shape, earns no
    residence), `unclassified` (scanned, not yet read).
    """
    allowed = {"in-the-core-gate", "validation-theatre", "unclassified"}
    for test_id, entry in _ledger()["entries"].items():
        assert entry.get("status") in allowed, f"{test_id}: bad status"
        assert entry.get("note", "").strip(), f"{test_id}: no written reason"
        assert entry.get("shape", "").strip(), f"{test_id}: no shape recorded"


def _core_gate_files() -> list:
    """The core suite, read off the gate that runs it — never re-typed here.

    ``tools/quality_gate_system.py`` is the single source of truth for which
    files "must always pass". Parsing its list rather than copying it means the
    two cannot drift: adding a file there is immediately in scope here.
    """
    import ast

    tool = ROOT / "tools" / "quality_gate_system.py"
    tree = ast.parse(tool.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign)
                and any(getattr(t, "id", None) == "core_test_files" for t in node.targets)):
            files = [el.value for el in node.value.elts if isinstance(el, ast.Constant)]
            assert files, "core_test_files parsed empty — the gate's shape changed"
            return files
    raise AssertionError(
        "tools/quality_gate_system.py no longer assigns core_test_files — this "
        "test, and CLAUDE.md's core-suite figures, are reading a list that moved")


def test_every_ledgered_test_is_still_collected_and_the_split_is_derived():
    """The debt is stated as a split, and the exhibit is actually exhibited.

    Two things, because they share one collection run.

    **(1) The split.** The ledger's own README names the problem: "a test that
    cannot fail has passed no gate, yet it is counted in every 'N passing'
    figure the project quotes." This project already has a rule for exactly that
    shape — the round trips are never quoted as a total, only as "144 hold by
    `same_graph` and 3 by stable re-emission", with "always state the split" in
    writing. The same rule applied here makes the suite headline honest:
    **5,098 passing, of which 63 cannot fail.** Pinned here so the figure is
    generated rather than narrated.

    **(2) A third way an entry can go quiet.** `all_test_ids` reads the AST, so
    it sees a function that pytest never *collects* — one whose class got
    renamed off `Test*`, or whose file moved under a `norecursedirs` path. Such
    a test is present and inadmissible, so both the shrink and removal halves
    stay silent, while it contributes nothing to any run. Requiring each
    ledgered id to appear in a real collection closes that.
    """
    import subprocess

    ledger = _ledger()["entries"]
    files = sorted({v["path"] for v in ledger.values()})

    out = subprocess.run(
        [sys.executable, "-m", "pytest", *files, "-q", "--collect-only",
         "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True, timeout=600,
    ).stdout

    def _norm(line):
        # "tests/x.py::Cls::test_m[p]" -> "x::Cls.test_m", the ledger's spelling
        path, rest = line.split("::", 1)
        stem = path.split("/")[-1][: -len(".py")]
        return f"{stem}::{rest.split('[')[0].replace('::', '.')}"

    collected = [_norm(l.strip()) for l in out.splitlines() if "::" in l]
    assert collected, f"collected nothing from {files}:\n{out[-2000:]}"

    uncollected = sorted(set(ledger) - set(collected))
    assert not uncollected, (
        f"{len(uncollected)} ledgered test(s) are in the source but pytest does "
        f"not collect them:\n  " + "\n  ".join(uncollected)
        + "\n\nAn exhibit nobody runs is not an exhibit. Check for a class "
          "renamed off Test*, or a file moved out of collection.")

    ledgered_items = [c for c in collected if c in ledger]
    assert (len(ledger), len(ledgered_items)) == (63, 63), (
        f"the debt moved: {len(ledger)} ledger entries, {len(ledgered_items)} "
        f"collected items. CLAUDE.md quotes the suite as 'N passing, of which 63 "
        f"cannot fail' — re-pin both together, and never quote the total alone.")


def test_the_core_gates_figures_are_derived_not_narrated():
    """CLAUDE.md's "171 core tests, 1 of which cannot fail" — generated here.

    Standing rule 4: *a narrated number is generated or asserted; a figure that
    lives only in prose is a figure nobody is keeping.* Both figures were prose
    only until 2026-09-21. They were also both correct, which is the point — the
    risk is not that a narrated number is wrong today but that nothing tells you
    the day it stops being. CLAUDE.md carried "~118 core tests" against a real
    166 for a long time that way, and that is standing caution 8.

    The second figure is the one that matters. The core gate is the suite this
    project says must always pass; a test inside it that *cannot* fail is the
    exact defect the admission gate exists to find, and ten of them once sat
    there — shielded, not scrutinised, by being named core. Pinning the count at
    1 means the eleventh cannot come back quietly.

    Both numbers are pinned exactly and never floored, in this project's idiom:
    a moved figure is read, understood, and re-pinned deliberately.

    Re-pinned 166 → 167 on 2026-11-26 (the conformance arc's Phase 3 item 3):
    ``test_beta_proof_exercises.py`` went from 20 tests to 21, when its two IT+
    tests that held the engine to the reused line became two that hold the copy
    and a third that holds the join as the derived rule.

    Re-pinned 167 → 171 the same day (Phase 3 item 4):
    ``test_subgraph_closure_validation.py`` gained four tests of what a
    selection names and what its closure adds beyond that.
    """
    import subprocess

    files = _core_gate_files()
    assert len(files) == 11, f"the core gate now names {len(files)} files, not 11"

    out = subprocess.run(
        [sys.executable, "-m", "pytest", *files, "-q", "--tb=no", "-p", "no:cacheprovider"],
        cwd=ROOT, capture_output=True, text=True, timeout=600,
    ).stdout
    match = re.search(r"(\d+) passed", out)
    assert match, f"could not read a pass count from the core gate run:\n{out[-2000:]}"
    passed = int(match.group(1))

    core_paths = {f.split("/")[-1] for f in files}
    inadmissible = sorted(f.test_id for f in scan_suite()
                          if f.path.split("/")[-1] in core_paths)

    assert (passed, len(inadmissible)) == (171, 1), (
        f"the core gate's figures moved: {passed} tests pass and {len(inadmissible)} "
        f"cannot fail ({inadmissible}). CLAUDE.md quotes 171 and 1 — read why this "
        f"moved, then re-pin both here and there. A test that cannot fail entering "
        f"the core gate is the defect this whole gate exists to catch."
    )


def test_the_admission_scan_never_consults_the_code_it_judges():
    """The instrument must not import what it measures.

    ``admission_scan`` is a pure AST reader: it parses test files as text and
    executes none of them, so no amount of cleverness in the code under test can
    influence the verdict. CLAUDE.md states this as a property of the
    instrument; this is the guard that makes it one.

    Directly modelled on ``test_calculus_legal.test_legal_never_consults_the
    _engine``, which does the same for ``legal()``. That guard existed; this one
    did not, though the claim was written the same way.
    """
    import admission_scan

    source = Path(admission_scan.__file__).read_text(encoding="utf-8")
    code = "\n".join(line for line in source.splitlines()
                     if not line.lstrip().startswith("#"))
    for forbidden in ("egi_core_dau", "formal_transformation_rules", "tomos_service",
                      "egif_parser_dau", "rule_interaction", "sys.path"):
        assert forbidden not in code, (
            f"admission_scan imports or reaches {forbidden!r}. It judges the suite "
            f"by reading source text; the moment it executes or imports what it "
            f"measures, a passing verdict stops being independent evidence.")


def _fake(test_id: str):
    """One scan result, with only the field the two halves compare on."""
    return Inadmissible(test_id=test_id, path="tests/test_x.py", lineno=1, reason="assert True")


def test_the_new_half_bites_on_an_unrecorded_test():
    """An inadmissible test absent from the ledger is reported as new.

    Until 2026-09-21 neither ledger half had a falsifier. The comparison lived
    inline in the gate test, so exercising it meant re-writing it — which proves
    nothing about the code the gate runs. The comparison is now a function and
    this is the falsifier for it. Cf. ``test_calculus_ledger``, which has
    carried seven of these for the same idiom since the suite was built.
    """
    found = {"a::t1": _fake("a::t1"), "b::t2": _fake("b::t2")}
    ledger = {"a::t1": {"status": "validation-theatre"}}
    assert new_against_ledger(found, ledger) == ["b::t2"]


def test_the_shrink_half_bites_on_a_repaired_test():
    """A ledgered test that can now fail is reported — 'shrink this entry'."""
    found = {"a::t1": _fake("a::t1")}
    ledger = {"a::t1": {"status": "validation-theatre"},
              "b::t2": {"status": "validation-theatre"}}
    assert repaired_against_ledger(found, ledger) == ["b::t2"]


def test_a_repair_and_a_deletion_are_told_apart():
    """The two ways a ledgered id stops being found must not read alike.

    One ledgered test is repaired (still in the suite, no longer inadmissible);
    the other is deleted (gone from the suite entirely). The shrink half must
    claim only the first, and the removal half only the second.
    """
    ledger = {"a::t_repaired": {"status": "validation-theatre"},
              "a::t_deleted": {"status": "validation-theatre"}}
    found = {}                                   # neither is inadmissible now
    present = {"a::t_repaired", "a::t_unrelated"}  # t_deleted is gone

    assert repaired_against_ledger(found, ledger, present) == ["a::t_repaired"]
    assert removed_against_ledger(ledger, present) == ["a::t_deleted"]

    # And without the presence oracle the old, conflating behaviour returns —
    # pinned so the regression is visible rather than silent.
    assert repaired_against_ledger(found, ledger) == ["a::t_deleted", "a::t_repaired"]


def test_the_presence_oracle_sees_the_whole_suite():
    """`all_test_ids` must find admissible tests too, or the split is a no-op.

    If it only returned what `scan_suite` returns, every ledgered id would look
    present and `removed_against_ledger` would never speak.
    """
    ids = all_test_ids()
    inadmissible = {f.test_id for f in scan_suite()}
    assert inadmissible <= ids, "the presence oracle misses inadmissible tests"
    assert len(ids) > len(inadmissible) * 10, (
        f"the presence oracle found only {len(ids)} ids against "
        f"{len(inadmissible)} inadmissible — it is not seeing the whole suite")
    # This very test is admissible, and must be in there.
    assert "test_admission::test_the_presence_oracle_sees_the_whole_suite" in ids


def test_both_halves_are_silent_when_the_ledger_matches_the_scan():
    """And the silence is shown to be earned, not structural.

    The pair above prove each half can speak; this proves it stops speaking when
    it should. Without this, a half hard-wired to report everything would pass
    both falsifiers.
    """
    found = {"a::t1": _fake("a::t1"), "b::t2": _fake("b::t2")}
    ledger = {"a::t1": {"status": "validation-theatre"},
              "b::t2": {"status": "in-the-core-gate"}}
    assert new_against_ledger(found, ledger) == []
    assert repaired_against_ledger(found, ledger) == []


def test_the_scan_catches_a_test_that_cannot_fail():
    """The instrument is shown to bite before its silence means anything.

    Three shapes, hand-built: a swallowed assertion, `assert True` alone, and a
    body whose only call is swallowed. Plus two that must NOT be flagged — an
    imported asserting helper, and a does-not-raise test — because a scan that
    over-reports would fill the ledger with tests that are fine.
    """
    import tempfile
    from pathlib import Path

    from admission_scan import _asserting_helpers_across_suite, scan_file

    source = '''
def helper_that_asserts(x):
    assert x

def test_swallowed():
    try:
        assert 1 == 2
    except Exception as e:
        print(e)

def test_only_true():
    print("ok")
    assert True

def test_swallowed_call():
    try:
        compute_something()
    except Exception as e:
        print(e)

def test_uses_an_asserting_helper():
    helper_that_asserts(compute_something())

def test_does_not_raise():
    attest_correspondence(1, 2)
'''
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "test_fixture.py"
        p.write_text(source)
        flagged = {f.test_id.split("::")[1]
                   for f in scan_file(p, _asserting_helpers_across_suite(Path(d)))}

    assert flagged == {"test_swallowed", "test_only_true", "test_swallowed_call"}, (
        f"the scan flagged {sorted(flagged)}")
