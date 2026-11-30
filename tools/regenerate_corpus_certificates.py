#!/usr/bin/env python3
"""Give each stored chain step the certificate it earns — the corpus
regeneration of the calculus-conformance directive's Phase 4.

    uv run python tools/regenerate_corpus_certificates.py            # dry run: what would change
    uv run python tools/regenerate_corpus_certificates.py --write    # rewrite the chain files

**What is rewritten.** One file per universe of discourse: ``history/chain.jsonl``,
and in it only the lines of the steps that gain something. **No state file is
touched**: every certificate is made on the stored states, in their own ids,
so the graphs the corpus holds are the graphs it held.

**Per step** (calculus-conformance specification §3.4, §5 and §5a):

* an inference recorded as one of Dau's rules is replayed from its stored
  source through the door (``certificate_record.legacy_record``); the replay
  must reproduce the stored result (``same_graph``) and its certificate is
  stored with the step;
* an ``IT-`` of a copy standing on its original's own line — one step when it
  was recorded, not one deiteration since ruling R13 — is re-recorded as the
  derived rule ``DEITERATE_JOINED`` with the sequence of rules it amounts to
  (ruling R5's legacy expansion); since ruling R21 the same for a copy on a
  line from a context enclosing its original's, and an ``IT+`` of an edge on
  such a line is re-recorded as ``ITERATE_AND_JOIN``;
* a neutral act records that the graph is as it was (R6);
* a derived inference recorded no expansion and no arguments to rebuild one
  from. Its chain's builder is run, the builder's own transform for that step
  is applied to the STORED source state, and the certificates the door issues
  are the step's record — after the result is checked ``same_graph`` to the
  stored one;
* an ampliative act, an extension and a composition step are left as they
  are: no certificate is asked of them;
* **a step whose stored certificate today's kernel rejects is made again**
  (2026-11-29), by the same road a step with none would take, and stamped with
  today's ``rule_version``. The kernel's reading of a rule can change — it did
  that day, when the author ruled that the identity edge iteration adds runs
  as Dau's version of 23 January 2008 has it — and a certificate issued under
  the old reading then fails its re-check though the step it vouches for is
  as lawful as it was. A derived step recorded by name with its selection
  (``DEITERATE_JOINED``, ``ITERATE_AND_JOIN``) is replayed from those; one a
  builder made, by the builder's transform. A certificate the kernel still accepts is left alone,
  whatever version it carries.

**Before a chain is written** every state the builder made is checked
``same_graph`` to the stored state of that id, every stored certificate is
re-checked by the kernel on the stored states (``tomos_service.recheck_chain``),
and ``chain_report`` must say ``certified`` of every inference and neutral act.
A chain that does not pass is reported and not written.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
for p in (str(ROOT / "src"), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

import calculus_certify  # noqa: E402
import dau_kernel  # noqa: E402
from act_classes import (  # noqa: E402
    INFERENTIAL_DERIVED, INFERENTIAL_PRIMITIVE, NEUTRAL, act_class,
)
from certificate_record import (  # noqa: E402
    CERTIFIED, RULE_VERSION, chain_report, identity_record, legacy_record, recheck,
)
from dau_kernel import ACCEPTED, REJECTED, UNJUDGED  # noqa: E402
from egi_io import load_egi_json  # noqa: E402
from tomos_service import (  # noqa: E402
    TransformationChain, chain_step_from_record, recheck_chain,
)

# The builder of each chain that records a derived step, or a step this
# regeneration re-records under another rule: (module, function). The builder
# is the only place the arguments of a derived step are written down.
BUILDERS: Dict[str, Tuple[str, str]] = {
    "barbara": ("build_barbara_chain", "build_barbara_chain"),
    "group_identity": ("build_group_identity_chain", "build_group_identity_chain"),
    "episode_discharge": ("build_episode_discharge_demo", "build"),
    "beta_modus_ponens": ("build_beta_modus_ponens_chain", "build_beta_modus_ponens_chain"),
    "beta_converse_mp": ("build_beta_converse_chain", "build_beta_converse_chain"),
}


# The derived rules a chain step records by name, with what replays them; and
# the rule each old single step is re-recorded as when it is expanded.
BY_NAME = ("DEITERATE_JOINED", "ITERATE_AND_JOIN")
EXPANDS_TO = {"IT-": "DEITERATE_JOINED", "IT+": "ITERATE_AND_JOIN"}


@dataclass
class StepChange:
    step_id: str
    was: str                       # the rule name as stored
    now: str                       # the rule name as it will be written
    act_class: Optional[str]
    what: str                      # "certificate attached" | "re-recorded as …" | "left as it is" | a problem
    rules: List[str] = field(default_factory=list)     # the moves of the certificate
    status: Optional[str] = None                       # the certificate's status
    problem: bool = False


@dataclass
class ChainPlan:
    uod_id: str
    chain_file: Path
    lines: List[str]               # the file as it will be written
    changes: List[StepChange]
    problems: List[str]

    @property
    def rewritten(self) -> int:
        return sum(1 for a, b in zip(self.lines, self.chain_file.read_text().splitlines()) if a != b)


def _built(uod_id: str):
    """The builder's chain, and the transform it applied at each derived step
    (by step index)."""
    from proof_authoring import ProofChain

    module, function = BUILDERS[uod_id]
    transforms: Dict[int, Callable] = {}
    original = ProofChain.apply_derived

    def recording_apply_derived(self, rule_name, transform, **kw):
        transforms[len(self._steps)] = transform
        return original(self, rule_name, transform, **kw)

    ProofChain.apply_derived = recording_apply_derived
    try:
        chain, _uod = getattr(importlib.import_module(module), function)()
    finally:
        ProofChain.apply_derived = original
    return chain, transforms


def _stored(chain_file: Path) -> TransformationChain:
    """The chain as its file and its state files hold it, nothing re-checked."""
    initial, steps = None, []
    for line in chain_file.read_text().splitlines():
        if not line.strip():
            continue
        obj = json.loads(line)
        if obj.get("type") == "initial":
            initial = obj["initial_state_id"]
        elif obj.get("type") == "step":
            steps.append(chain_step_from_record(obj))
    needed = {initial} | {s.from_state_id for s in steps} | {s.to_state_id for s in steps}
    states = {sid: load_egi_json(chain_file.parent / "states" / f"{sid}.egi.json")
              for sid in sorted(needed)}
    return TransformationChain(initial, steps, states)


def plan_chain(root: Path, uod_id: str) -> ChainPlan:
    """What regenerating one chain would write. Nothing is written. ``root``
    is searched for the chain's ``<uod_id>/history/chain.jsonl``."""
    chain_file = next(p for p in sorted(root.rglob("history/chain.jsonl"))
                      if p.parent.parent.name == uod_id)
    stored = _stored(chain_file)
    raw = chain_file.read_text().splitlines()
    problems: List[str] = []
    changes: List[StepChange] = []

    built, transforms = (None, {})
    if uod_id in BUILDERS:
        built, transforms = _built(uod_id)
        if len(built.steps) != len(stored.steps):
            problems.append(f"the builder makes {len(built.steps)} steps and the corpus "
                            f"stores {len(stored.steps)}")
        for sid, state in stored.states.items():
            if sid not in built.states or not dau_kernel.same_graph(built.states[sid], state):
                problems.append(f"state {sid}: the builder's graph is not the stored one")

    index_of = {s.step_id: i for i, s in enumerate(stored.steps)}
    out: List[str] = []
    for line in raw:
        obj = json.loads(line) if line.strip() else None
        if not obj or obj.get("type") != "step":
            out.append(line)
            continue
        step = chain_step_from_record(obj)
        i = index_of[step.step_id]
        source, result = stored.states[step.from_state_id], stored.states[step.to_state_id]
        try:
            kind: Optional[str] = act_class(step.rule_name)
        except KeyError:
            kind = None
        change = StepChange(step.step_id, step.rule_name, step.rule_name, kind, "left as it is")
        changes.append(change)
        asked = kind in (INFERENTIAL_PRIMITIVE, INFERENTIAL_DERIVED, NEUTRAL)
        stale = (asked and step.certificate is not None
                 and recheck(step.certificate, source, result)[0] == REJECTED)
        if not asked or (step.certificate is not None and not stale):
            out.append(line)
            continue

        record: Optional[Dict[str, Any]] = None
        if kind == NEUTRAL:
            record = identity_record(source, result)
        elif kind == INFERENTIAL_PRIMITIVE:
            record, why = legacy_record(step, source, result)
            if record is None:
                change.what, change.problem = f"no certificate: {why}", True
        else:
            transform = transforms.get(i)
            if (step.parameters or {}).get("rule") in BY_NAME:
                # Recorded by name with its candidate, in the stored state's
                # own ids — which the builder's transform, resolved against
                # the builder's state, does not share.
                from proof_authoring import replay_step

                def transform(state, _params=step.parameters):
                    return replay_step(state, _params)
            if transform is None:
                change.what, change.problem = (
                    "no certificate: a derived step, and no builder says how it was made", True)
            else:
                try:
                    with calculus_certify.recording() as seen:
                        replayed = transform(source)
                except Exception as exc:
                    change.what, change.problem = (
                        f"no certificate: the builder's step did not go through on the "
                        f"stored state: {type(exc).__name__}: {exc}", True)
                else:
                    if not dau_kernel.same_graph(replayed, result):
                        change.what, change.problem = (
                            "no certificate: the builder's step does not reproduce the "
                            "stored result", True)
                    else:
                        from proof_authoring import step_certificate
                        record = step_certificate(step.rule_name, seen, source, replayed)
        if record is None:
            problems.append(f"{step.step_id} ({step.rule_name}): {change.what}")
            out.append(line)
            continue

        change.status = record["status"]
        change.rules = [s["rule"] for s in record.get("steps", [])] or ["(identity)"]
        change.what = "certificate made again" if stale else "certificate attached"
        obj["rule_version"] = RULE_VERSION
        obj["certificate"] = record
        if stale and (obj.get("parameters") or {}).get("rule") in BY_NAME:
            # the derivation this tool wrote beside the old certificate
            obj["parameters"] = {**obj["parameters"], "derivation": list(change.rules)}
        if record.get("expanded_from"):
            # R5's legacy expansion: the old single step is the derived rule now.
            derived = EXPANDS_TO[record["expanded_from"]]
            change.now = obj["rule_name"] = derived
            change.act_class = INFERENTIAL_DERIVED
            change.what = f"re-recorded as {derived}, certificate attached"
            params = dict(obj.get("parameters") or {})
            params.update({"rule": derived, "derived": True,
                           "derivation": list(change.rules)})
            if derived == "ITERATE_AND_JOIN":
                # the old step joined none of the subgraph's own lines
                params["joins"] = []
            twin = built.steps[i] if built is not None and i < len(built.steps) else None
            if twin is not None and twin.rule_name == derived:
                # the builder's wording for the step, which says what it now does
                for key in ("peirce_label", "description"):
                    if key in twin.parameters:
                        params[key] = twin.parameters[key]
                obj["user_annotation"] = twin.user_annotation
            obj["parameters"] = params
        if record["status"] == UNJUDGED:
            # The author's ruling of 2026-11-28: an unjudged step is stored as
            # unjudged and named; the history is certified except for it.
            change.what += " — UNJUDGED: " + (record.get("why")
                                                or record["steps"][0].get("why", ""))
        elif record["status"] != ACCEPTED:
            change.problem = True
            problems.append(f"{step.step_id} ({change.now}): the certificate is "
                            f"{record['status']}: {record.get('why', '')}")
        out.append(json.dumps(obj))

    # The chain as it would stand: re-checked by the kernel alone, on the
    # stored states, and every inference and neutral act certified.
    new_steps = [chain_step_from_record(json.loads(line)) for line in out
                 if line.strip() and json.loads(line).get("type") == "step"]
    new_chain = TransformationChain(stored.initial_state_id, new_steps, stored.states)
    try:
        recheck_chain(new_chain)
    except Exception as exc:
        problems.append(f"the regenerated chain does not survive its re-check: {exc}")
    for report in chain_report(new_chain, replay=False):
        if report.act_class in (INFERENTIAL_PRIMITIVE, INFERENTIAL_DERIVED, NEUTRAL) \
                and report.standing not in (CERTIFIED, UNJUDGED):
            note = f"{report.step_id} ({report.rule_name}) stands {report.standing}: {report.why}"
            if note not in problems and not any(report.step_id in p for p in problems):
                problems.append(note)
    return ChainPlan(uod_id, chain_file, out, changes, problems)


def plan_corpus(tomos_root: Path) -> List[ChainPlan]:
    ids = sorted(p.parent.parent.name for p in tomos_root.rglob("history/chain.jsonl"))
    return [plan_chain(tomos_root, uod_id) for uod_id in ids]


def write(plan: ChainPlan) -> bool:
    """Write one chain file. A chain with a problem is not written."""
    if plan.problems:
        return False
    text = plan.chain_file.read_text()
    plan.chain_file.write_text("\n".join(plan.lines) + ("\n" if text.endswith("\n") else ""),
                               encoding="utf-8")
    return True


def report(plans: List[ChainPlan]) -> str:
    lines: List[str] = []
    total = {"steps": 0, "attached": 0, "re-recorded": 0, "remade": 0, "left": 0, "problems": 0,
             "unjudged": 0}
    for plan in plans:
        attached = [c for c in plan.changes if c.what.startswith("certificate attached")]
        unjudged = [c for c in plan.changes if c.status == UNJUDGED]
        renamed = [c for c in plan.changes if c.what.startswith("re-recorded")]
        left = [c for c in plan.changes if c.what == "left as it is"]
        remade = [c for c in plan.changes if c.what.startswith("certificate made again")]
        total["remade"] += len(remade)
        total["steps"] += len(plan.changes)
        total["attached"] += len(attached)
        total["re-recorded"] += len(renamed)
        total["left"] += len(left)
        total["problems"] += len(plan.problems)
        total["unjudged"] += len(unjudged)
        by_class: Dict[str, int] = {}
        for c in attached + renamed:
            by_class[c.act_class or "?"] = by_class.get(c.act_class or "?", 0) + 1
        lines.append(f"{plan.uod_id}: {len(plan.changes)} steps — "
                     f"{len(attached) + len(renamed)} gain a certificate "
                     f"({', '.join(f'{n} {k}' for k, n in sorted(by_class.items())) or 'none'}), "
                     f"{len(remade)} remade, "
                     f"{len(left)} left as they are; {plan.rewritten} lines of chain.jsonl change")
        for c in remade:
            lines.append(f"    {c.step_id}: {c.now}, its certificate made again  "
                         f"[{' · '.join(c.rules)}]")
        for c in renamed:
            lines.append(f"    {c.step_id}: {c.was} -> {c.now}  [{' · '.join(c.rules)}]")
        for c in attached:
            if c.act_class == INFERENTIAL_DERIVED:
                lines.append(f"    {c.step_id}: {c.was}  [{' · '.join(c.rules)}]")
        for c in unjudged:
            lines.append(f"    {c.step_id}: {c.now} is UNJUDGED and named as such: "
                         f"{c.what.split('UNJUDGED: ', 1)[-1]}")
        for p in plan.problems:
            lines.append(f"    PROBLEM {p}")
    lines.append("")
    lines.append(f"{len(plans)} chains, {total['steps']} steps: {total['attached']} certificates "
                 f"attached, {total['re-recorded']} steps re-recorded with one, "
                 f"{total['remade']} certificates the kernel no longer accepted made again, "
                 f"{total['left']} left as they are, {total['unjudged']} of the certificates "
                 f"unjudged, {total['problems']} problems. "
                 "No state file is rewritten.")
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--tomos-root", default=str(ROOT / "tomos"))
    parser.add_argument("--write", action="store_true",
                        help="rewrite the chain files (default: report only)")
    args = parser.parse_args(argv)
    plans = plan_corpus(Path(args.tomos_root))
    print(report(plans))
    if not args.write:
        print("\nDry run: nothing was written.")
        return 1 if any(p.problems for p in plans) else 0
    written = sum(1 for p in plans if p.rewritten and write(p))
    print(f"\nWrote {written} chain files.")
    return 1 if any(p.problems for p in plans) else 0


if __name__ == "__main__":
    raise SystemExit(main())
