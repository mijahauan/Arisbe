"""The certificate as it is stored with a chain step, and its re-check
(calculus-conformance specification §3.2, §3.3 and §5; Phase 4, 2026-11-28).

A stored certificate is the list of Dau's moves a recorded step amounts to,
with the graph each one produced. Re-checking it asks the kernel about each
move on the graphs that are stored, and asks nothing of the rule engine: the
module's imports are held to that below.
"""
import ast
import json
from pathlib import Path

import pytest

import calculus_certify
import certificate_record
import dau_kernel
import derived_rules
from calculus_certify import Act, certify, recording
from certificate_record import (
    CertificateRejected, from_recording, identity_record, recheck,
)
from dau_kernel import ACCEPTED, REJECTED, UNJUDGED
from egi_core_dau import Edge
from egif_parser_dau import parse_egif


def _edge(g, relation):
    return next(e for e in g.nu if g.rel[e] == relation)


def _through_json(record):
    return json.loads(json.dumps(record))


# -- one step ----------------------------------------------------------------

def test_a_primitive_step_s_record_is_its_one_move_and_rechecks():
    g = parse_egif("(P *x)")
    with recording() as seen:
        h, cert = certify(g, Act("protocol", "DC+", (_edge(g, "P"),), g.sheet))
    assert [c for c, _g, _h in seen] == [cert]
    record = from_recording(seen, g, h)
    assert record["status"] == ACCEPTED and "graphs" not in record
    (step,) = record["steps"]
    assert step["rule"] == "DC+" and step["selection"] == [_edge(g, "P")]
    assert step["target"] == g.sheet and step["status"] == ACCEPTED
    assert recheck(_through_json(record), g, h) == (ACCEPTED, "")


def test_a_recording_sees_nothing_issued_outside_it_and_no_dry_run():
    g = parse_egif("(P *x)")
    certify(g, Act("protocol", "DC+", (_edge(g, "P"),), g.sheet))
    with recording() as seen:
        state = calculus_certify.rule_interaction.begin_interaction("DC+", g)
        calculus_certify.rule_interaction.advance_interaction(state, [_edge(g, "P")])
        calculus_certify.protocol_apply(state, selection=[_edge(g, "P")], dry_run=True)
    assert seen == []
    with recording() as outer:
        with recording() as inner:
            certify(g, Act("protocol", "DC+", (_edge(g, "P"),), g.sheet))
        certify(g, Act("protocol", "DC+", (_edge(g, "P"),), g.sheet))
    assert len(inner) == 1 and len(outer) == 2


# -- a derived rule's expansion ----------------------------------------------

def _joined():
    g = parse_egif("*x (P x) ~[ (Q x) ]")
    cut = next(c.id for c in g.Cut)
    x = next(v.id for v in g.V)
    with recording() as seen:
        h, derivation = derived_rules.iterate_and_join(g, [_edge(g, "P")], cut, joins=[x])
    return g, h, seen, derivation


def test_a_derived_rule_s_record_holds_every_step_and_the_graphs_between():
    g, h, seen, derivation = _joined()
    record = from_recording(seen, g, h)
    assert [s["rule"] for s in record["steps"]] == derivation
    assert derivation == ["ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]
    assert record["status"] == ACCEPTED
    assert len(record["graphs"]) == len(derivation) - 1
    assert recheck(_through_json(record), g, h) == (ACCEPTED, "")


def test_the_recheck_reads_the_stored_graphs_and_calls_no_engine(monkeypatch):
    g, h, seen, _ = _joined()
    record = _through_json(from_recording(seen, g, h))

    def no_engine(*_a, **_k):
        raise AssertionError("the re-check reached the rule engine")

    monkeypatch.setattr(calculus_certify, "_perform", no_engine)
    monkeypatch.setattr(calculus_certify.FormalTransformationEngine, "apply_rule", no_engine)
    assert recheck(record, g, h) == (ACCEPTED, "")


def test_the_module_that_rechecks_imports_no_engine_code():
    """What a re-check rests on: the kernel, the data model's reader, and the
    act classes (which import the kernel only). The engine is reached by one
    function, ``legacy_record``, which imports the door — and, for the one old
    move that expands (R13), the derived rule — inside its own body: it
    replays a step recorded before certificates were, and says so."""
    tree = ast.parse(Path(certificate_record.__file__).read_text())
    top = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            top |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            top.add(node.module)
    assert top <= {"__future__", "dataclasses", "typing", "dau_kernel", "egi_io", "act_classes"}
    inside = {node.module if isinstance(node, ast.ImportFrom) else node.names[0].name
              for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef)
              for node in ast.walk(fn) if isinstance(node, (ast.Import, ast.ImportFrom))}
    assert inside == {"calculus_certify", "derived_rules"}
    (owner,) = {fn.name for fn in ast.walk(tree) if isinstance(fn, ast.FunctionDef)
                for node in ast.walk(fn) if isinstance(node, (ast.Import, ast.ImportFrom))}
    assert owner == "legacy_record"


# -- chain of custody (R9) ---------------------------------------------------

def test_a_graph_changed_between_two_certificates_breaks_custody():
    """The shape universal instantiation had until 2026-11-28: an accepted
    iteration, an identity edge scribed by the data model's own constructor,
    an accepted merge. Each certificate is accepted and the record is not."""
    g = parse_egif("~[ (M *x) ~[ (P x) ] ] ~[ (S *y) ~[ (M y) ] ]")
    cuts = {c.id for c in g.Cut}
    a1 = next(c for c in g.area[g.sheet] if any(g.rel.get(e) == "M" for e in g.area[c]))
    a2 = next(c for c in g.area[g.sheet] if any(g.rel.get(e) == "S" for e in g.area[c]))
    inner = next(x for x in g.area[a2] if x in cuts)
    y = g.nu[next(e for e in g.area[inner] if g.rel.get(e) == "M")][0]
    with recording() as seen:
        before = {v.id for v in g.V}
        h, _ = certify(g, Act("engine", "IT+", (a1,), inner))
        (z,) = {v.id for v in h.V} - before
        h = h.with_edge(Edge(id="by_no_rule"), (y, z), "=", h.get_context(z))
        h, _ = certify(h, Act("merge-unchecked", "MERGE_VERTICES", (y, z, "by_no_rule"),
                              dau_rule="MERGE_VERTICES"))
    assert [c.status for c, _g, _h in seen] == [ACCEPTED, ACCEPTED]
    record = from_recording(seen, g, h)
    assert record["status"] == REJECTED
    assert "custody" in record["why"] and "step 2" in record["why"]


def test_a_result_no_step_produced_breaks_custody():
    g = parse_egif("(P *x)")
    with recording() as seen:
        h, _ = certify(g, Act("protocol", "DC+", (_edge(g, "P"),), g.sheet))
    other = parse_egif("(P *x) (Q x)")
    assert from_recording(seen, g, other)["status"] == REJECTED
    assert from_recording([], g, other)["status"] == REJECTED      # changed by no rule at all
    assert from_recording([], g, g)["status"] == ACCEPTED          # nothing done, nothing changed


# -- what a re-check catches -------------------------------------------------

def test_a_record_that_was_altered_is_rejected_on_recheck():
    g, h, seen, _ = _joined()
    record = _through_json(from_recording(seen, g, h))

    renamed = json.loads(json.dumps(record))
    renamed["steps"][1]["rule"] = "ERA"                     # the move is not the one performed
    assert recheck(renamed, g, h)[0] == REJECTED

    shortened = json.loads(json.dumps(record))
    del shortened["steps"][-1]                              # a step is missing
    assert recheck(shortened, g, h)[0] == REJECTED

    assert recheck(record, g, parse_egif("*x (P x) ~[ (Q x) ]"))[0] == REJECTED   # another result
    assert recheck(record, parse_egif("(P *x)"), h)[0] == REJECTED                 # another source


def test_a_step_the_kernel_cannot_judge_makes_the_record_unjudged(monkeypatch):
    g = parse_egif("(P *x)")
    monkeypatch.setattr(dau_kernel, "check_step",
                        lambda *_a, **_k: dau_kernel.StepCheck(UNJUDGED, "not judged: this test"))
    with recording() as seen:
        h, _ = certify(g, Act("protocol", "DC+", (_edge(g, "P"),), g.sheet))
    record = from_recording(seen, g, h)
    assert record["status"] == UNJUDGED
    assert recheck(record, g, h) == (UNJUDGED, "step 1 (DC+): not judged: this test")


def test_a_kernel_that_falls_over_on_recheck_is_reported_and_not_raised(monkeypatch):
    g = parse_egif("(P *x)")
    with recording() as seen:
        h, _ = certify(g, Act("protocol", "DC+", (_edge(g, "P"),), g.sheet))
    record = from_recording(seen, g, h)

    def broken(*_a, **_k):
        raise RuntimeError("the judge fell over")

    monkeypatch.setattr(dau_kernel, "check_step", broken)
    status, why = recheck(record, g, h)
    assert status == certificate_record.KERNEL_CRASHED and "the judge fell over" in why


# -- a neutral act -----------------------------------------------------------

def test_a_neutral_act_s_record_is_that_the_content_is_unchanged():
    """R6: PEEL, the traces and the surveys are certified as leaving the graph
    as it was."""
    g = parse_egif("(P *x) ~[ (Q x) ]")
    assert identity_record(g, g)["status"] == ACCEPTED
    assert recheck(identity_record(g, g), g, parse_egif("(P *x) ~[ (Q x) ]")) == (ACCEPTED, "")
    changed = parse_egif("(P *x)")
    assert identity_record(g, changed)["status"] == REJECTED
    assert recheck(identity_record(g, g), g, changed)[0] == REJECTED


def test_the_exception_carries_the_step_and_the_reason():
    exc = CertificateRejected("step-3", "UI", "step 2 (INS_EDGE): not a legal INS_EDGE")
    assert exc.step_id == "step-3" and "UI" in str(exc) and "INS_EDGE" in str(exc)
    with pytest.raises(CertificateRejected):
        raise exc
