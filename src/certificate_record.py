"""A certificate as it is stored with a chain step, and its re-check
(calculus-conformance specification §3.2, §3.3 and §5).

``calculus_certify`` issues a certificate for every rule application. This
module turns the certificates issued while one recorded step was made into the
record kept with that step, and checks such a record again when it is read.

**The record.** The moves the step amounts to, in order, each with the
kernel's verdict when it was issued; and, where there is more than one, the
graph each move but the last produced. With the step's own source and result
states that is every graph the kernel needs::

    {"status": "accepted",
     "steps":  [{"rule": "IT+", "selection": [...], "target": "...", ...}, ...],
     "graphs": [<egi_io dict>, ...]}          # len(steps) - 1 of them

**Chain of custody (ruling R9).** Each certificate must have been issued on
the graph the one before it produced, the first on the step's source, and the
last must have produced the step's result. A record whose steps are each
accepted but do not join up is rejected: something changed the graph by no
rule.

**The re-check asks the kernel and nothing else.** ``recheck`` reads the
stored graphs and calls ``dau_kernel.check_step`` on each consecutive pair. It
does not replay the step, so it does not trust the engine that made it. The
one function here that reaches the engine is ``legacy_record``, for a step
recorded before certificates were (``rule_version`` 0): it replays the step
through the door and returns the certificate that replay earns today.

``RULE_VERSION`` is written on every step recorded from now on. It names the
reading of Dau's rules the engine and the kernel shared when the step was
made. A step without one is version 0. 1 is the reading the conformance arc's
Phase 3 left, with ruling R13 of 2026-11-28 (given the day version 1 was
introduced, before any stored chain carried it). **2, since 2026-11-29, is
Dau's version of 23 January 2008** (the author's rulings R18 and R20): the
identity edge an iteration adds runs from the copy to the vertex already there
(Def 15.2, p.164) where version 1 ran it the other way, as the version of 13
September 2006 has it, and an identity edge may be turned round (Def 12.14,
p.137). A version-1 certificate that holds such an edge is rejected on
re-check; one that holds none is as good as it was, and is not rewritten.
**3, since R21 (the author's ruling of 2026-11-29),** reads a subgraph as Def
12.10 (p.132) has it: an iteration or deiteration whose edge hooks a vertex
standing outside the subgraph's context is not one step, and is recorded as
the derived rule that adds a vertex to the ligature first (Def 12.14, p.137).
A certificate of an earlier version that holds such a step is rejected on
re-check; any other is as good as it was.
**4, since R27 (the author's ruling of 2026-11-30),** reads the merge's edge
with its orientation: ν(e) = (v₁, v₂), and v₂ — the vertex at the second end
— is the one erased (Def 16.6, p.174). Earlier versions took the edge either
way. A certificate of an earlier version whose merge runs against its edge is
rejected on re-check; the corpus held none, and nothing was remade (R28: a
certificate today's kernel accepts keeps the version it was issued under).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

import dau_kernel
from act_classes import (
    INFERENTIAL_DERIVED, INFERENTIAL_PRIMITIVE, NEUTRAL, act_class,
)
from dau_kernel import ACCEPTED, REJECTED, UNJUDGED, Move
from egi_io import from_dict, to_dict

RULE_VERSION = 4
KERNEL_CRASHED = "kernel-crashed"

# Worst first: a record is as good as its worst step.
_ORDER = (REJECTED, KERNEL_CRASHED, UNJUDGED, ACCEPTED)

G = Any    # RelationalGraphWithCuts


class CertificateRejected(Exception):
    """A stored certificate does not survive its re-check: the kernel rejects
    a step of it on the graphs that are stored. The history that carries it
    is not a derivation in Dau's calculus as it stands."""

    def __init__(self, step_id: str, rule_name: str, why: str):
        self.step_id, self.rule_name, self.why = step_id, rule_name, why
        super().__init__(f"{step_id} ({rule_name}): {why}")


# -- writing -----------------------------------------------------------------

def _same(a: G, b: G) -> bool:
    """The same graph, element for element and id for id."""
    return a is b or to_dict(a) == to_dict(b)


def _step(cert: Any) -> Dict[str, Any]:
    move = cert.steps[0]
    out: Dict[str, Any] = {"rule": move.rule}
    if move.selection:
        out["selection"] = list(move.selection)
    if move.target is not None:
        out["target"] = move.target
    if move.content is not None:
        out["content"] = move.content
    if move.hooks:
        out["hooks"] = [list(h) for h in move.hooks]
    if move.links:
        out["links"] = [list(x) for x in move.links]
    out["status"] = cert.status
    if cert.why:
        out["why"] = cert.why
    out["way"], out["engine_rule"] = cert.way, cert.engine_rule
    return out


def _worst(statuses: Sequence[str]) -> str:
    return min(statuses, key=_ORDER.index) if statuses else ACCEPTED


def from_recording(seen: Sequence[Tuple[Any, G, G]], source: G, result: G) -> Dict[str, Any]:
    """The record of one step, from the certificates issued while it was made
    (``calculus_certify.recording``): ``(certificate, issued on, vouches for)``
    in order. ``source`` and ``result`` are the step's own two states."""
    steps = [_step(cert) for cert, _g, _h in seen]
    status, why = _worst([s["status"] for s in steps]), ""
    produced = [source] + [h for _c, _g, h in seen]
    for i, (_cert, issued_on, _h) in enumerate(seen):
        if not _same(issued_on, produced[i]):
            status = REJECTED
            why = (f"custody: step {i + 1} ({steps[i]['rule']}) was issued on a graph "
                   + ("that is not the step's source" if i == 0
                      else f"step {i} did not produce"))
            break
    else:
        if not _same(produced[-1], result):
            status = REJECTED
            why = ("custody: the recorded result is not the graph the last step produced"
                   if seen else "custody: the graph was changed and no rule was applied")
    record: Dict[str, Any] = {"status": status, "steps": steps}
    if why:
        record["why"] = why
    if len(seen) > 1:
        record["graphs"] = [to_dict(h) for _c, _g, h in seen[:-1]]
    return record


def identity_record(source: G, result: G) -> Dict[str, Any]:
    """The record of a neutral act (ruling R6): the graph is as it was."""
    same = _same(source, result) or dau_kernel.same_graph(source, result)
    record: Dict[str, Any] = {"kind": "identity", "status": ACCEPTED if same else REJECTED}
    if not same:
        record["why"] = "the graph changed across an act recorded as leaving it unchanged"
    return record


# -- reading -----------------------------------------------------------------

def _move(step: Dict[str, Any]) -> Move:
    return Move(step["rule"], tuple(step.get("selection") or ()), step.get("target"),
                step.get("content"), tuple(tuple(h) for h in step.get("hooks") or ()),
                tuple(tuple(x) for x in step.get("links") or ()))


def recheck(record: Dict[str, Any], source: G, result: G) -> Tuple[str, str]:
    """Ask the kernel again. ``(status, why)``: REJECTED at the first step the
    kernel rejects; otherwise the worst verdict among the steps, with the
    reason of the first step that earned it. No engine code is reached."""
    if record.get("kind") == "identity":
        if _same(source, result) or dau_kernel.same_graph(source, result):
            return ACCEPTED, ""
        return REJECTED, "the graph changed across an act recorded as leaving it unchanged"
    steps = record.get("steps") or []
    graphs = [source] + [from_dict(d) for d in record.get("graphs") or []] + [result]
    if not steps:
        if _same(source, result):
            return ACCEPTED, ""
        return REJECTED, "the graph was changed and the record holds no step"
    if len(graphs) != len(steps) + 1:
        return REJECTED, (f"the record holds {len(steps)} steps and "
                          f"{len(graphs) - 2} graphs between them")
    status, why = ACCEPTED, ""
    for i, step in enumerate(steps):
        try:
            check = dau_kernel.check_step(graphs[i], _move(step), graphs[i + 1])
            verdict, reason = check.status, check.why
        except Exception as exc:
            verdict, reason = KERNEL_CRASHED, f"{type(exc).__name__}: {exc}"
        if verdict == ACCEPTED:
            continue
        said = f"step {i + 1} ({step['rule']}): {reason}"
        if verdict == REJECTED:
            return REJECTED, said
        if _ORDER.index(verdict) < _ORDER.index(status):
            status, why = verdict, said
    return status, why


# -- a step recorded before certificates were (rule_version 0) ---------------

def legacy_record(step: Any, source: G, result: G) -> Tuple[Optional[Dict[str, Any]], str]:
    """The certificate a step recorded without one earns today (R5's legacy
    expansion). ``(record, why)``; the record is ``None`` when none can be
    made, and ``why`` says so.

    A primitive step is replayed from its stored source through the door, by
    the parameters it recorded; the record is that replay's certificate when
    the replay reproduces the stored result. A derived step recorded no
    expansion and no parameters to rebuild one from, so it has none
    (specification §3.4: an opaque derived step is not admitted to a certified
    history). A neutral act needs no replay.

    One old move does expand (R13, 2026-11-28): an ``IT-`` of a copy standing
    on its original's own line was one step when it was recorded and is not
    one deiteration. It is replayed by ``derived_rules.deiterate_joined``, and
    the record is that rule's sequence — split, turn, deiterate, merge — marked
    ``"expanded_from": "IT-"``.

    And since R21 (2026-11-29) a second, with the same old ``IT-`` where the
    line stands further out: an ``IT+`` of an edge on a line from a context
    enclosing its own was one step and is none of Dau's. It is replayed by
    ``derived_rules.iterate_and_join``, joining no line of the subgraph's own
    area — the old move copied those and left them apart — and marked
    ``"expanded_from": "IT+"``."""
    try:
        kind = act_class(step.rule_name)
    except KeyError:
        return None, f"no class is recorded for the act {step.rule_name!r}"
    if kind == NEUTRAL:
        return identity_record(source, result), ""
    if kind == INFERENTIAL_DERIVED:
        return None, "a derived step recorded without its expansion"
    if kind != INFERENTIAL_PRIMITIVE:
        return None, f"no certificate is asked of a step of class {kind}"
    import calculus_certify
    from calculus_certify import Act

    params = step.parameters or {}
    act = Act("protocol", step.rule_name, tuple(params.get("selection") or ()),
              params.get("target_area"), params.get("egif_content"))
    expanded = None
    try:
        with calculus_certify.recording() as seen:
            replayed, _cert = calculus_certify.certify(source, act)
    except Exception as exc:               # a refusal, a rejection, or a step the door cannot drive
        from derived_rules import legacy_expansion

        expansion = legacy_expansion(step.rule_name, str(exc))
        if expansion is None:
            return None, f"the replay did not go through: {type(exc).__name__}: {exc}"
        try:
            with calculus_certify.recording() as seen:
                replayed, _derivation = expansion(source, act.selection, act.target)
        except Exception as again:
            return None, f"the replay did not go through: {type(again).__name__}: {again}"
        expanded = step.rule_name
    if not dau_kernel.same_graph(replayed, result):
        return None, "the replay does not reproduce the recorded result"
    # The replay mints its own ids; the record is of the replay, on its graphs.
    record = from_recording(seen, source, replayed)
    record["replayed"] = True
    if expanded:
        record["expanded_from"] = expanded
    return record, ""


# -- a whole chain -----------------------------------------------------------

CERTIFIED = "certified"            # a stored certificate, accepted on re-check
BY_REPLAY = "certified-by-replay"  # no stored certificate; today's replay is accepted
NOT_ASKED = "not-asked"            # ampliative, composition, extension: outside the claim
UNCERTIFIED = "uncertified"        # an inferential or neutral step with nothing that vouches


@dataclass(frozen=True)
class StepReport:
    step_id: str
    rule_name: str
    act_class: Optional[str]
    rule_version: int
    standing: str            # CERTIFIED | BY_REPLAY | NOT_ASKED | UNCERTIFIED | a kernel verdict
    why: str = ""


def chain_report(chain: Any, *, replay: bool = True) -> List[StepReport]:
    """What vouches for each step of a chain, step by step. A stored
    certificate is re-checked by the kernel; a step without one is replayed
    (unless ``replay`` is false) and stands by that replay or not at all."""
    out: List[StepReport] = []
    for step in chain.steps:
        try:
            kind: Optional[str] = act_class(step.rule_name)
        except KeyError:
            kind = None
        version = getattr(step, "rule_version", 0)
        source, result = chain.states[step.from_state_id], chain.states[step.to_state_id]
        record = getattr(step, "certificate", None)
        if record is not None:              # a stored certificate is checked, whatever the act
            status, why = recheck(record, source, result)
            standing = CERTIFIED if status == ACCEPTED else status
        elif kind not in (INFERENTIAL_PRIMITIVE, INFERENTIAL_DERIVED, NEUTRAL):
            standing, why = (NOT_ASKED, "") if kind else (UNCERTIFIED, "the act has no class")
        elif replay:
            made, why = legacy_record(step, source, result)
            if made is None:
                standing = UNCERTIFIED
            else:
                standing = BY_REPLAY if made["status"] == ACCEPTED else made["status"]
                why = made.get("why", "")
        else:
            standing, why = UNCERTIFIED, "no certificate is stored"
        out.append(StepReport(step.step_id, step.rule_name, kind, version, standing, why))
    return out
