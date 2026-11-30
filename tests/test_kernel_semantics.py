"""What the kernel licenses, evaluated — with the engine left out.

The soundness layer (``tests/test_calculus_soundness.py``) evaluates the graph
the ENGINE made of each move, and the structure layer holds that graph to the
kernel's. So a result the kernel licenses and the engine never makes was
evaluated by nothing: the second orientation of an identity link, the named
twin of a split, any extension other than the one shape the engine builds.
The calculus-conformance specification's §8, criterion 4, asks that "the
Tarski differential tests run against the kernel itself", and until
2026-11-29 that half was met only through the engine.

Here the kernel is walked alone. For every move it calls legal, each result
it licenses is built by its own constructors (``dau_kernel.LICENSED``) and
evaluated by the evaluator written from Dau's semantics (``tests/tarski.py``)
in the direction Dau gives the rule: erasure and insertion one way, every
other rule both ways. For the two rules that license an unbounded family —
extension and rearrangement — a catalogue of shapes is built, each of which
the kernel must itself accept.

The walk is ``tests/kernel_semantics.py``; the moves, graphs, budgets and the
evaluation are the calculus suite's own.
"""
from collections import Counter

import pytest

import calculus_certify
import dau_kernel
import kernel_semantics
from calculus_ledger import assert_extent
from calculus_run import graphs_for, MODES
from kernel_semantics import walk


def _extent(mode):
    result = walk(mode)
    return {"forms": dict(sorted(result.counts.items())), "not built": dict(sorted(result.not_built.items()))}


def _no_failures(mode):
    result = walk(mode)
    assert not result.failures, f"{len(result.failures)} licensed result(s) fail Dau's direction:\n" + \
        "\n".join(f"  {key}: {detail}" for key, detail in result.failures[:20])


def test_every_result_the_kernel_licenses_keeps_meaning_in_dau_s_direction():
    _no_failures("default")


def test_kernel_semantics_extent():
    assert_extent("default:kernel-semantics", _extent("default"))


@pytest.mark.exhaustive
@pytest.mark.exhaustive_kernel
def test_every_result_the_kernel_licenses_keeps_meaning_exhaustive():
    _no_failures("exhaustive")


@pytest.mark.exhaustive
@pytest.mark.exhaustive_kernel
def test_kernel_semantics_extent_exhaustive():
    assert_extent("exhaustive:kernel-semantics", _extent("exhaustive"))


def test_every_judged_rule_has_a_result_evaluated():
    """A rule the walk never reaches is a rule this file says nothing about."""
    reached = {key.split(":")[1] for key, n in walk("default").counts.items()
               if n and key.split(":")[1] != "not"}       # "not:<rule>:too-large" evaluates nothing
    judged = {rule.name for rule in dau_kernel.RULE_TABLE if rule.judged}
    assert reached == judged


def test_the_shapes_a_family_is_walked_in_are_shapes_the_kernel_accepts():
    """The catalogue is ours, not Dau's: a shape in it that the kernel rejected
    would be evaluated here and licensed nowhere."""
    assert not [key for key in walk("default").not_built if ":catalogue-shape-rejected" in key]


def test_the_walk_calls_no_engine(monkeypatch):
    """The stress tier walked with every way into the engine replaced by a
    function that raises."""
    def no_engine(*_a, **_k):
        raise AssertionError("the kernel-only walk reached the rule engine")

    for name in ("certify", "_perform", "protocol_apply", "engine_apply", "rule_apply",
                 "insert_apply", "merge_unchecked", "split_unchecked"):
        monkeypatch.setattr(calculus_certify, name, no_engine)
    monkeypatch.setattr(calculus_certify.FormalTransformationEngine, "apply_rule", no_engine)
    monkeypatch.setattr(calculus_certify.LigatureManipulationEngine, "apply_rule", no_engine)
    monkeypatch.setattr(kernel_semantics, "apply_move", no_engine, raising=False)
    result = kernel_semantics.walk_graphs(MODES["default"], "S", graphs_for(MODES["default"], "S"))
    assert sum(result.counts.values()) > 0 and not result.failures


def test_the_walk_bites_on_a_result_the_kernel_should_not_license(monkeypatch):
    """A merge "licensed" as the erasure of its identity edge alone: G still
    entails the result, and the result no longer entails G."""
    graphs = [(n, g) for n, g in graphs_for(MODES["default"], "S") if n == "three-vertex-ligature"]
    planted = dict(dau_kernel.LICENSED)
    planted["MERGE_VERTICES"] = lambda g, m, h: ([dau_kernel.remove(g, [m.selection[2]])], "")
    monkeypatch.setattr(dau_kernel, "LICENSED", planted)
    result = kernel_semantics.walk_graphs(MODES["default"], "S", graphs)
    kinds = Counter(detail.split(" at size")[0] for key, detail in result.failures
                    if "|MERGE_VERTICES|" in key)
    assert kinds["NOT AN EQUIVALENCE"] > 0
