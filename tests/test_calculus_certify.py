"""``certify`` in observe mode, and the gate of Phase 2.

The directive's gate: *the kernel rejects exactly the moves the ledger's SEVERE,
DIFFERS and NOT-AN-EQUIVALENCE entries describe, and nothing else.* It is stated
here over the calculus suite's default run, where every move reaches the engine
through ``calculus_certify.certify`` and carries the certificate that came back.

What that sentence covers and what it does not: the suite drives the protocol
for the six rules (and the other ways in for the rules only they serve), so the
gate is a statement about those paths. The engine called directly and the game
engine's way in are measured by ``tests/test_certify_paths.py`` instead.

Since Phase 3 item 5 (2026-11-27) the kernel rejects nothing in the default
run: every family whose moves it rejected has been conformed. Both sides of the
gate are then empty, and an empty comparison shows nothing by its silence, so
its bite is held by a departure built by hand
(``test_the_gate_bites_on_a_departure_built_by_hand``).
"""
from collections import Counter

import pytest

import calculus_certify
import dau_kernel
from calculus_certify import Act, CalculusViolation, certify, name_move
from calculus_apply import Outcome
from calculus_classifiers import failure_kind
from calculus_layers import LAYERS
from calculus_run import Record, run
from dau_kernel import ACCEPTED, REJECTED, UNJUDGED, Move
from egif_parser_dau import parse_egif


@pytest.fixture(scope="module")
def observed():
    """Every applied move of the default run, by key: the kernel's verdict on
    it, and the kinds of failure the three layers found on it."""
    result = run("default")
    verdicts = result.verdicts
    moves = {key: key.split("|")[2] for key in verdicts}
    kinds = {}
    for layer, result in result.layers.items():
        for failure in result.failures:
            kinds.setdefault(failure.key, set()).add(failure_kind(layer, failure.detail))
    return verdicts, kinds, moves


def test_every_applied_move_is_certified_and_the_kernel_never_crashes(observed):
    verdicts, _kinds, _moves = observed
    statuses = Counter(s for ss in verdicts.values() for s in ss)
    assert set(statuses) <= {ACCEPTED, REJECTED, UNJUDGED}, statuses
    assert statuses[ACCEPTED] and statuses[UNJUDGED]


def test_one_instance_key_gets_one_verdict(observed):
    """The ledger is keyed by instance. If two moves sharing a key were judged
    differently, the comparison below would be about keys and not about moves."""
    verdicts, _kinds, _moves = observed
    assert {k: v for k, v in verdicts.items() if len(v) != 1} == {}


GATE_KINDS = {"SEVERE", "DIFFERS", "NOT AN EQUIVALENCE"}


def _gate(verdicts, kinds, moves):
    """The gate's comparison: the moves the kernel alone rejects, and the moves
    a layer alone describes with one of the three kinds, each counted by rule."""
    rejected = {k for k, v in verdicts.items() if v == {REJECTED}}
    described = {k for k, ks in kinds.items() if ks & GATE_KINDS and k in verdicts}
    return (Counter(moves[k] for k in rejected - described),
            Counter(moves[k] for k in described - rejected))


def test_the_kernel_rejects_exactly_what_the_ledger_describes(observed):
    """The gate. Left side: the instances the kernel rejected. Right side: the
    instances on which a layer recorded a failure of one of the three kinds —
    all of them ledgered, since the suite is green. Both are empty since Phase
    3 item 5; the test below shows the comparison would not be quiet about a
    departure."""
    only_kernel, only_ledger = _gate(*observed)
    assert (only_kernel, only_ledger) == (Counter(), Counter()), (
        f"rejected by the kernel and described by no such entry: {dict(only_kernel)}; "
        f"described by an entry and not rejected: {dict(only_ledger)}")


def test_the_gate_bites_on_a_departure_built_by_hand():
    """The last departure the default run held, rebuilt by hand: named a
    subject on the sheet and a cut as its spot, the protocol used to insert the
    double cut in the subject's own area (``dc-plus-ignores-target``, retired
    2026-11-27). Both instruments see it — the kernel rejects that graph as the
    move named, and the refusal layer scores an engine that applies the move
    SEVERE — and the comparison is quiet only when both do."""
    g = parse_egif('(P "a") ~[ (Q "b") ]')
    p = next(e for e in g.nu if g.rel[e] == "P")
    cut = next(c.id for c in g.Cut)
    named = Move("DC+", (p,), cut)
    old_result, _ = certify(g, Act("protocol", "DC+", (p,)))      # in the subject's own area
    assert dau_kernel.check_step(g, named, old_result).status == REJECTED

    verdict, why = dau_kernel.legal(g, named)
    record = Record("A", "by-hand", g, named, "A|by-hand|DC+|spot", Outcome(True, old_result, ""),
                    verdict, why)
    _label, detail = LAYERS["refusal"](record, {})
    assert failure_kind("refusal", detail) == "SEVERE"

    key, moves = record.key, {record.key: "DC+"}
    assert _gate({key: {REJECTED}}, {key: {"SEVERE"}}, moves) == (Counter(), Counter())
    assert _gate({key: {REJECTED}}, {}, moves) == (Counter({"DC+": 1}), Counter())
    assert _gate({key: {ACCEPTED}}, {key: {"SEVERE"}}, moves) == (Counter(), Counter({"DC+": 1}))


def test_the_failure_kinds_are_the_ones_the_gate_names(observed):
    """The gate names three kinds. If the layers grow a fourth that describes
    an applied move, the gate must be re-read rather than quietly pass."""
    _verdicts, kinds, _moves = observed
    assert set().union(*kinds.values()) <= GATE_KINDS | {"INCOMPLETE"}


# -- naming ------------------------------------------------------------------

def _ids(g):
    edge = next(iter(g.nu))
    return edge, g.nu[edge][0] if g.nu[edge] else None


def test_a_request_is_named_by_dau_s_rule_not_the_engine_s():
    g = parse_egif("[*x] ~[ (P *y) ]")
    lone = next(v.id for v in g.V if not dau_kernel.edges_on(g, v.id))
    cut = next(c.id for c in g.Cut)
    edge, y = _ids(g)
    assert name_move(g, "HEAVY_DOT", (), cut) == Move("VERTEX_INS", (), cut)
    assert name_move(g, "ERA", [lone]) == Move("VERTEX_ERA", (lone,))
    assert name_move(g, "ERA", [y]).rule == "ERA"            # a vertex with an edge on it
    assert name_move(g, "ERA", [edge], target=cut) == Move("ERA", (edge,))   # Dau's ERA has no target
    assert name_move(g, "INS", (), cut, "(Q *z)") == Move("INS", (), cut, "(Q *z)")


def test_a_double_cut_with_no_spot_is_named_as_the_engine_reads_it():
    """R4: the convenience is kept, and what it enclosed is recorded."""
    g = parse_egif("(P *x) ~[ (Q *y) ]")
    q = next(e for e in g.nu if g.rel[e] == "Q")
    cut = next(c.id for c in g.Cut)
    assert name_move(g, "DC+", [q]) == Move("DC+", (q,), cut)
    whole = name_move(g, "DC+", [])
    assert whole.target == g.sheet and set(whole.selection) == set(g.area[g.sheet])


# -- the door ----------------------------------------------------------------

def test_certify_returns_the_engine_s_graph_and_an_accepted_certificate():
    g = parse_egif("(P *x)")
    edge, _ = _ids(g)
    h, cert = certify(g, Act("protocol", "DC+", (edge,), g.sheet))
    assert cert.accepted and cert.steps == (Move("DC+", (edge,), g.sheet),)
    assert len(h.Cut) == 2


def _misnamed(g):
    """A move the kernel must reject whatever the engine's state of repair: the
    engine draws a double cut round the edge, and the act says it was Dau's
    erasure of that edge. The example used to be one of the engine's own
    departures — ERA taking the vertex an edge isolated, then ERA closing a
    vertex selection over its edges — and Phase 3 conformed each in turn
    (items 2 and 4, 2026-11-26). A certificate exists to catch an engine that
    does something other than the move named; this names that directly."""
    edge, _ = _ids(g)
    return Act("protocol", "DC+", (edge,), g.sheet, dau_rule="ERA")


def test_observe_mode_counts_a_rejection_and_changes_nothing(monkeypatch):
    """What the door did from Phase 2 until Phase 4, and still does when
    ``ARISBE_CERTIFY=observe`` is set: the engine's result comes back
    untouched; the certificate says the kernel did not accept it as the move
    named."""
    g = parse_egif("(P *x)")
    key = ("protocol", "DC+", "ERA", REJECTED)
    before = calculus_certify.OBSERVED.counts[key]
    monkeypatch.setattr(calculus_certify, "MODE", "observe")
    h, cert = certify(g, _misnamed(g))
    assert cert.status == REJECTED and cert.steps[0].rule == "ERA"
    assert len(h.Cut) == 2                      # the engine did what it was asked
    assert calculus_certify.OBSERVED.counts[key] == before + 1


def test_the_door_enforces_unless_it_is_told_to_observe():
    """Phase 4 of the conformance arc (2026-11-28): enforcing is what the door
    does when nothing says otherwise. Read from a fresh interpreter, so the
    answer does not depend on how this suite was started."""
    import os
    import subprocess
    import sys

    def mode(**extra):
        env = {k: v for k, v in os.environ.items() if k != "ARISBE_CERTIFY"}
        env.update(extra)
        out = subprocess.run(
            [sys.executable, "-c", "import calculus_certify; print(calculus_certify.MODE)"],
            env=env, capture_output=True, text=True, check=True,
            cwd=os.path.dirname(os.path.abspath(calculus_certify.__file__)))
        return out.stdout.strip()

    assert mode() == "enforce"
    assert mode(ARISBE_CERTIFY="observe") == "observe"


def test_enforce_mode_raises_on_a_rejected_step(monkeypatch):
    """The kernel rejects, the door raises, and the caller gets no graph. An
    accepted move passes as before."""
    g = parse_egif("(P *x)")
    edge, _vertex = _ids(g)
    monkeypatch.setattr(calculus_certify, "MODE", "enforce")
    key = ("protocol", "DC+", "ERA", REJECTED)
    before = calculus_certify.OBSERVED.counts[key]
    with pytest.raises(CalculusViolation) as caught:
        certify(g, _misnamed(g))
    assert caught.value.certificate.status == REJECTED
    assert calculus_certify.OBSERVED.counts[key] == before + 1      # counted before it is raised
    h, cert = certify(g, Act("protocol", "DC+", (edge,), g.sheet))
    assert cert.accepted


def test_enforce_mode_raises_on_a_rejection_only(monkeypatch):
    """Specification 3.3: the door raises "when the kernel rejects a step". A
    step the kernel cannot judge, and a kernel that falls over, are recorded
    in the certificate and reach the caller with the engine's graph."""
    g = parse_egif("(P *x)")
    edge, _ = _ids(g)
    monkeypatch.setattr(calculus_certify, "MODE", "enforce")
    monkeypatch.setattr(dau_kernel, "check_step",
                        lambda *_a, **_k: dau_kernel.StepCheck(UNJUDGED, "not judged: by this test"))
    h, cert = certify(g, Act("protocol", "DC+", (edge,), g.sheet))
    assert cert.status == UNJUDGED and len(h.Cut) == 2

    def broken(*_a, **_k):
        raise RuntimeError("the judge fell over")

    monkeypatch.setattr(dau_kernel, "check_step", broken)
    h, cert = certify(g, Act("protocol", "DC+", (edge,), g.sheet))
    assert cert.status == calculus_certify.KERNEL_CRASHED and len(h.Cut) == 2


def test_a_refusal_is_the_engine_s_own_and_carries_no_certificate():
    g = parse_egif("~[ (P *x) ]")
    edge, _ = _ids(g)
    with pytest.raises(AssertionError):        # ERA in a negative context
        certify(g, Act("protocol", "ERA", (edge,)))


def test_a_kernel_crash_is_counted_and_never_reaches_the_caller(monkeypatch):
    g = parse_egif("(P *x)")
    edge, _ = _ids(g)

    def broken(*_a, **_k):
        raise RuntimeError("the judge fell over")

    monkeypatch.setattr(dau_kernel, "check_step", broken)
    h, cert = certify(g, Act("protocol", "DC+", (edge,), g.sheet))
    assert cert.status == calculus_certify.KERNEL_CRASHED and len(h.Cut) == 2


# Every applied move of the default run, by Dau rule and the kernel's verdict.
# Generated, not narrated: `run("default").certified`, summed over the tiers.
# Phase 3's gate for each family is its `rejected` row falling to zero.
CERTIFIED_DEFAULT = {
    "CONSTANT_EXISTENCE:accepted": 1564,
    "CONSTANT_IDENTITY:accepted": 30,
    # Phase 3, item 5 (2026-11-27): DC+'s 2,542 rejections were a subject with
    # a spot that was not its own area, applied in the subject's area with the
    # spot ignored (dc-plus-ignores-target). The protocol refuses the spot now,
    # so they are no longer applied and DC+ has no rejected row. Its unjudged
    # row fell from 79 to 11: the 68 were the same move on quotation-bearing
    # graphs, where the kernel abstains.
    # Phase 3, item 6 (2026-11-27): a cut named with some of its contents is
    # the cut. DC+ gains 325 accepted moves, ERA 306 and IT+ 514, every one
    # refused until then for standing in more than one area. The unjudged rows
    # of DC+ (+3) and ERA (+9) are moves on quotation-bearing graphs: a whole
    # exhibit named with some of its quoted ink, and — ERA only — a whole
    # exhibit, or a plain cut holding one, which the protocol used to refuse
    # because it passes a cut with its contents and the quotation guard read
    # them as a reach inside the oval.
    "DC+:accepted": 2541, "DC+:unjudged": 14,
    "DC-:accepted": 29,
    # Phase 3, item 2 (2026-11-26): 285 of ERA's 578 rejections were an edge
    # erased together with the vertex it isolated; they are accepted now, and
    # so are 6 erasures of an edge on a quoting name that the engine used to
    # refuse. The 293 left were a vertex selection closed over its edges
    # (era-auto-closes-a-vertex-selection). Phase 3, item 4 (the same day):
    # the engine refuses that selection and offers the closure, so the 293 are
    # no longer applied and ERA has no rejected row.
    # Item 6: see DC+ above.
    "ERA:accepted": 1830, "ERA:unjudged": 12,
    "EXTEND_LIGATURE:accepted": 602, "EXTEND_LIGATURE:unjudged": 4,
    "INS:accepted": 1461,
    # Phase 3, item 9 (2026-11-27): INS_EDGE is a rule of its own. No such move
    # was applied before; the suite now offers every area and vertex, and the
    # legal candidates are performed.
    "INS_EDGE:accepted": 468,
    # Phase 3, item 3 (2026-11-26): 124 of IT+'s 514 rejections were a copy
    # that reused a vertex of the source area in a deeper target; the engine
    # copies it now. The 390 left are a vertex selection closed over its edges
    # (it-plus-auto-closes-a-vertex-selection), which is item 4's. The accepted
    # row grew by the moves a link adds to the enumeration (Def 15.2, p.164).
    # Phase 3, item 4 (the same day): the protocol iterates a selection as
    # named (the author's ruling R12), so those 390 are accepted and IT+ has
    # no rejected row. The unjudged row fell from 35 to 23: twelve linked
    # iterations on forcing_forces and swan_third_tense copied a quoting name
    # without its oval — the quotation guard looked at the selection, not at
    # what the copy would hold — and are refused now.
    # Item 6: see DC+ above.
    # R21 (2026-11-29): an edge hooked to a vertex outside the selection's
    # context is in no subgraph of it (Def 12.10, p.132), so 120 iterations
    # that copied such an edge onto the same outer vertex are refused now; the
    # derived rule adds a vertex to the ligature first (Def 12.14, p.137).
    "IT+:accepted": 7673, "IT+:unjudged": 23,
    "ITERATE_VERTEX:accepted": 470, "ITERATE_VERTEX:unjudged": 8,
    # Phase 3, item 7 (2026-11-27): IT- finds an original standing in the
    # candidate's own context, so 64 same-context deiterations the engine
    # refused are applied and accepted. Six more are applied and not judged:
    # one of two identity loops on one vertex (`*x (= x x) (= x x)`), where
    # the kernel does not model Def 15.2's Θ clause.
    # R13 (2026-11-28): the candidate is what one iteration inserts. Eleven
    # deiterations of a copy standing on its original's own line are refused
    # now (the derived rule DEITERATE_JOINED performs them), and so are the
    # six loops, which the kernel judges since it models the Θ clause. IT- has
    # no unjudged row.
    # 2026-11-29, the 2008 link (R20): two deiterations on the stress tier read
    # an identity edge scribed (w, copy) as iteration's link, which it was in
    # Dau's version of 2006 and is not in his version of 2008. They are
    # refused now; the edge is turned first.
    "IT-:accepted": 59,
    # 2026-11-29: the kernel builds the licensed result of each of the six
    # Chapter 16 rules, so the rows below are moves held to a built result
    # and no longer to counts — every one the engine made was accepted so.
    # The same day three graphs joined the stress tier (a ligature beside an
    # identity under a cut; a ligature of three vertices; a ligature with a
    # loop under a cut), which is where every row that grew that day grew:
    # 3,015 more applied moves, 2,693 of them iterations.
    # 41 until 2026-11-30 (R27): the enumerator offers each identity edge both
    # ways, and the 16 merges that ran against their edge are refused now.
    "MERGE_VERTICES:accepted": 25,
    "MOVE_BRANCHES:accepted": 8,
    # New 2026-11-29: turning an identity edge round (Def 12.14, p.137), every
    # identity edge of every graph, each accepted.
    "ORIENT_IDENTITY:accepted": 72,
    "REARRANGE_LIGATURE:accepted": 17,
    "RETRACT_LIGATURE:accepted": 13,
    "SPLIT_VERTEX:accepted": 1868, "SPLIT_VERTEX:unjudged": 13,
    # Phase 3, item 1 (2026-11-26): VERTEX_ERA's rejected row was 235, every one
    # a vertex erased with its edges by ERA standing in for a rule the engine
    # did not have. Its 98 accepted became 35 when the isolated constants went
    # to the rule Dau gives them, CONSTANT_EXISTENCE.
    "VERTEX_ERA:accepted": 35,
    "VERTEX_INS:accepted": 820,
}


def test_the_certificate_counts_are_pinned():
    """19,659 applied moves: 19,585 accepted, none rejected, 74 unjudged
    (19,675 and 19,601 until R27 took out 16 merges that ran against their edge).
    Before Phase 3's first family it was 13,257 / 9,273 / 3,869 / 115, with
    VERTEX_ERA and ERA carrying some too; before its second, 14,546 / 10,798 /
    3,634 / 114; before its third, 14,552 / 11,089 / 3,349 / 114 — the third
    also added 2,904 applied moves to the enumeration (IT+ with a link, and
    the second iteration clause), none of them rejected; before its fourth,
    17,456 / 14,089 / 3,225 / 142 — of which 293 ERA moves are refused now and
    so no longer applied, 390 IT+ moves are accepted, and 12 unjudged IT+
    moves that copied a quoting name are refused; before its fifth, 17,151 /
    14,479 / 2,542 / 130 — the 2,542 were DC+ with a spot that was not the
    subject's area, refused now with 68 unjudged moves of the same kind;
    before its sixth, 14,541 / 14,479 / 0 / 62 — the sixth applies 1,157 moves
    that were refused, a cut named with some of its contents: 1,145 accepted
    and 12 on quotation-bearing graphs, which the kernel does not judge;
    before its seventh, 15,698 / 15,624 / 0 / 74 — the seventh applies 70
    deiterations whose original stands in the candidate's own context: 64
    accepted and 6 the kernel does not judge; before its eighth, 15,768 /
    15,688 / 0 / 80 — the eighth applies 513 insertions of an isolated vertex
    into a positive context, every one accepted; before its ninth, 16,281 /
    16,201 / 0 / 80 — the ninth applies 446 insertions of an edge onto
    vertices already there, every one accepted; before R13's conformance,
    16,727 / 16,647 / 0 / 80 — it refuses eleven deiterations of a joined copy
    and judges six that were unjudged; before the stress tier grew by three
    graphs on 2026-11-29, 16,710 / 16,636 / 0 / 74; before iteration's link
    followed Dau's 2008 text the same day, 19,725 / 19,651 / 0 / 74 — two
    deiterations are refused now and 72 turns of an identity edge are applied;
    before R21 that day, 19,795 / 19,721 / 0 / 74 — 120 iterations of an edge
    on a line from outside its context are refused now."""
    counted = Counter()
    for key, n in run("default").certified.items():
        _tier, rule, status = key.split(":")
        counted[f"{rule}:{status}"] += n
    assert dict(counted) == CERTIFIED_DEFAULT
    by_status = Counter()
    for key, n in counted.items():
        by_status[key.split(":")[1]] += n
    assert by_status == {ACCEPTED: 19585, UNJUDGED: 74}


def test_the_rejections_are_the_two_layers_failures_move_for_move():
    result = run("default")
    kinds = Counter(failure_kind(layer, f.detail)
                    for layer, lr in result.layers.items() for f in lr.failures)
    rejected = sum(n for key, n in result.certified.items() if key.endswith(":" + REJECTED))
    assert rejected == kinds["SEVERE"] + kinds["DIFFERS"]
