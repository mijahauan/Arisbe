"""
proof_authoring — build a transformation chain by *applying* rules, with the
bookkeeping handled for you.

This is the action half of the authoring layer (the query half is
``eg_navigation``). ``ProofChain`` wraps the headless ``RuleInteraction``
protocol so that authoring a proof reads like the proof itself:

    chain = (
        ProofChain.from_blank()
        .apply("DC+", label="3i", note="Insert an empty double cut.")
        .apply("INS", insert="(P)", into=outer_cut, label="1i", note="…")
        .to_chain()
    )

Each ``apply`` resolves its selection/target **against the current state**
(so callers never thread ephemeral element ids between steps — they pass a
*locator*, a ``callable(egi) -> id``, typically built from ``eg_navigation``),
applies the rule through the engine (raising loudly on any rejected step), and
records a ``ChainStep`` with deterministic ids and timestamps. The result is a
``TransformationChain`` — a real Peircean reasoning episode
(``docs/CHAIN_OF_SEMIOSIS.md``), not a hand-authored sequence of states.

Why this exists: the Praeclarum dogfood
(``project-ergasterion-dogfood-findings``) showed that authoring a proof by
raw element id, with hand-written ``ChainStep`` construction per step, is the
real friction. The *logic* engine was solid; the *ergonomics* were the gap.
``ProofChain`` + ``eg_navigation`` close it.
"""

from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import calculus_certify
from act_classes import INFERENTIAL_DERIVED, INFERENTIAL_PRIMITIVE, NEUTRAL, act_class
from calculus_certify import Act, CalculusViolation, certify, recording
from certificate_record import RULE_VERSION, from_recording, identity_record
from dau_kernel import REJECTED
from egif_parser_dau import parse_egif
from egi_core_dau import RelationalGraphWithCuts
from rule_interaction import dc_plus_default_enclosure
from tomos_service import ChainStep, TransformationChain
from universe_of_discourse import (
    UniverseOfDiscourse,
    UoDCategory,
    UoDMetadata,
    UoDType,
)

# A locator resolves a selection/target against a concrete state at apply time.
Locator = Callable[[RelationalGraphWithCuts], Any]
Spec = Union[str, List[str], Locator, None]


def apply_rule(
    rule_name: str,
    egi: RelationalGraphWithCuts,
    *,
    selection=None,
    egif: Optional[str] = None,
    target: Optional[str] = None,
) -> RelationalGraphWithCuts:
    """Apply one Dau rule through the ``RuleInteraction`` protocol and return
    the resulting EGI. Raises ``AssertionError`` with the engine's own message
    on any rejected step — an unsound move fails loudly rather than silently
    producing a wrong graph.

    Since 2026-11-25 this goes through ``calculus_certify.certify`` (the one
    door to the engine), which drives the protocol exactly as this function
    used to and then has the kernel check the result. In observe mode that
    check is counted and changes nothing here.

    Calling conventions (mirroring the protocol):
      * ``INS`` — ``egif`` (content) + ``target`` (a negative area)
      * ``IT+`` — ``selection`` (source) + ``target`` (a nested area)
      * ``DC+`` — ``selection`` (elements to enclose) and/or ``target`` (the
        spot area); empty ``selection`` + a ``target`` inserts a truly empty
        double cut there; no ``target`` falls back to the whole/common-area wrap
      * ``DC-`` / ``ERA`` / ``IT-`` — ``selection`` only
    """
    return certify(egi, Act("protocol", rule_name, tuple(selection or ()), target, egif))[0]


def replay_step(
    egi: RelationalGraphWithCuts, params: Dict
) -> RelationalGraphWithCuts:
    """Re-apply one persisted chain step to ``egi`` from its ``parameters``.

    The selection / target ids in ``parameters`` index into the step's
    ``from_state`` snapshot, so replay is faithful when ``egi`` is that
    snapshot. Used to verify a loaded chain is a genuine sequence of sound
    rule applications (each step reproduces its ``to_state``).

    Two things since R13 (2026-11-28). A ``DEITERATE_JOINED`` step replays by
    the derived rule, from the candidate it recorded. And an ``IT-`` recorded
    before that ruling may name a copy standing on its original's own line,
    which is no longer one deiteration: it replays through the same derived
    rule — the *legacy expansion* of ruling R5, the recorded sequence of Dau's
    rules the old move amounted to.

    The same since R21 (2026-11-29) for iteration: an ``ITERATE_AND_JOIN``
    step replays by the derived rule, from the selection, target and joins it
    recorded; and an ``IT+`` or ``IT-`` recorded before that ruling on a line
    from outside its area replays through the derived rule that adds a vertex
    to the ligature first."""
    rule = params["rule"]
    if rule == "DEITERATE_JOINED":
        from derived_rules import deiterate_joined

        return deiterate_joined(egi, params.get("selection") or ())[0]
    if rule == "ITERATE_AND_JOIN":
        from derived_rules import iterate_and_join

        return iterate_and_join(egi, params.get("selection") or (),
                                params.get("target_area"), joins=params.get("joins"))[0]
    try:
        return apply_rule(
            rule,
            egi,
            selection=params.get("selection"),
            egif=params.get("egif_content"),
            target=params.get("target_area"),
        )
    except AssertionError as refusal:
        from derived_rules import legacy_expansion

        expansion = legacy_expansion(rule, str(refusal))
        if expansion is None:
            raise
        return expansion(egi, params.get("selection") or (), params.get("target_area"))[0]


def step_certificate(rule_name: str, seen, source: RelationalGraphWithCuts,
                     result: RelationalGraphWithCuts) -> Optional[Dict[str, Any]]:
    """The certificate a step named ``rule_name`` is recorded with
    (calculus-conformance specification §3.4), from the certificates the door
    issued while it was made (``calculus_certify.recording``).

    An inference — primitive or derived — records the moves it amounts to, in
    the chain of custody of ruling R9. A neutral act records that the graph is
    as it was (R6). An ampliative act, a composition step, an extension and an
    act no class knows record none.

    Unless the door is in observe mode, a record the kernel's verdicts or the
    chain of custody reject raises ``CalculusViolation``: such a step is not a
    sequence of Dau's rules, and is not recorded as one."""
    try:
        kind = act_class(rule_name)
    except KeyError:
        return None
    if kind == NEUTRAL:
        record = identity_record(source, result)
    elif kind in (INFERENTIAL_PRIMITIVE, INFERENTIAL_DERIVED):
        record = from_recording(seen, source, result)
    else:
        return None
    if record["status"] == REJECTED and calculus_certify.MODE == "enforce":
        raise CalculusViolation(record, f"{rule_name}: {record.get('why') or 'a step is rejected'}")
    return record


class ProofChain:
    """Accumulates a ``TransformationChain`` as rules are applied.

    Deterministic: state ids are ``s0, s1, …`` and timestamps step one second
    from a fixed base, so a built chain is byte-stable across runs (good for
    tests and reproducible corpus seeds)."""

    def __init__(
        self,
        initial_egi: RelationalGraphWithCuts,
        *,
        base_timestamp: str = "2026-06-03T00:00:00+00:00",
        initial_state_id: str = "s0",
    ):
        self._initial_id = initial_state_id
        self._states: Dict[str, RelationalGraphWithCuts] = {initial_state_id: initial_egi}
        self._steps: List[ChainStep] = []
        self._current_id = initial_state_id
        self._current = initial_egi
        self._base = datetime.fromisoformat(base_timestamp)

    @classmethod
    def from_blank(cls, **kw) -> "ProofChain":
        """Start from the blank sheet (⊤) — the context a theorem is proved
        against."""
        return cls(parse_egif(""), **kw)

    @classmethod
    def from_egif(cls, egif: str, **kw) -> "ProofChain":
        """Start from a graph given as EGIF (e.g. the conjunction of premises
        for a derivation)."""
        return cls(parse_egif(egif), **kw)

    @property
    def current(self) -> RelationalGraphWithCuts:
        """The current (most recently produced) state."""
        return self._current

    @property
    def current_state_id(self) -> str:
        return self._current_id

    def at(self, state_id: str) -> "ProofChain":
        """Move the cursor back to an already-recorded state, so the next
        ``apply`` **forks** a new line of development from there (two steps then
        share a ``from_state_id`` — the branch).  Returns ``self``."""
        if state_id not in self._states:
            raise KeyError(f"no recorded state '{state_id}' to branch from")
        self._current_id, self._current = state_id, self._states[state_id]
        return self

    def converge_last_into(self, state_id: str) -> "ProofChain":
        """Redirect the most recent step to an existing state it reproduces, so
        two lines of development **converge** (share a ``to_state_id``) — the
        alternate-proofs "diamond".  Refuses unless the produced graph is in fact
        the same graph (a genuine convergence, not a relabel)."""
        from eg_navigation import same_graph
        if not self._steps:
            raise ValueError("no step to converge")
        last = self._steps[-1]
        if state_id not in self._states:
            raise KeyError(f"no recorded state '{state_id}' to converge into")
        if not same_graph(self._states[last.to_state_id], self._states[state_id]):
            raise ValueError(
                f"refusing to converge: '{last.to_state_id}' is not the same graph "
                f"as '{state_id}'")
        import dataclasses
        orphan = last.to_state_id
        self._steps[-1] = dataclasses.replace(last, to_state_id=state_id)
        self._states.pop(orphan, None)
        self._current_id, self._current = state_id, self._states[state_id]
        return self

    def _resolve(self, spec: Spec):
        if spec is None:
            return None
        if callable(spec):
            spec = spec(self._current)
        return spec

    def apply(
        self,
        rule: str,
        *,
        select: Spec = None,
        insert: Optional[str] = None,
        into: Spec = None,
        label: Optional[str] = None,
        note: Optional[str] = None,
        branch: Optional[str] = None,
    ) -> "ProofChain":
        """Apply one rule and record the step. Returns ``self`` for chaining.

        Args:
            rule: One of ``DC+ DC- ERA INS IT+ IT-``, or one of two derived
                rules that take a selection as a primitive does:
                ``DEITERATE_JOINED`` (``select`` the candidate), the
                deiteration of a copy hooked onto a line it does not hold;
                and ``ITERATE_AND_JOIN`` (``select`` the source, ``into`` the
                destination), the iteration that extends a line of identity
                and the one that takes an edge on a line from outside its
                area. Both by ``derived_rules``.
            select: The selection (source/candidate/outer-cut). An id, a list
                of ids, or a locator ``callable(egi) -> id|list`` resolved
                against the current state.
            insert: EGIF content for ``INS``.
            into: The target area (``INS`` target / ``IT+`` destination). An id
                or a locator resolved against the current state.
            label: Peirce's rule label for this move (e.g. ``"2i"``).
            note: Human description, kept as the step's annotation.
        """
        selection = self._resolve(select)
        if isinstance(selection, str):
            selection = [selection]
        target = self._resolve(into)

        if rule == "DEITERATE_JOINED":
            # A derived rule that takes a selection as a primitive does (R13):
            # recorded as one step with its expansion, and with the candidate
            # and the rules applied, so ``replay_step`` can make it again.
            from derived_rules import deiterate_joined

            made: Dict[str, Any] = {"selection": list(selection or ())}

            def transform(g):
                h, made["derivation"] = deiterate_joined(g, made["selection"])
                return h

            return self.apply_derived("DEITERATE_JOINED", transform, label=label,
                                      note=note, params=made, branch=branch)

        if rule == "ITERATE_AND_JOIN":
            # The same for iteration (R21): one step with its expansion, and
            # with what ``replay_step`` needs to make it again.
            from derived_rules import iterate_and_join

            made = {"selection": list(selection or ()), "target_area": target}

            def transform(g):
                h, made["derivation"] = iterate_and_join(
                    g, made["selection"], made["target_area"])
                return h

            return self.apply_derived("ITERATE_AND_JOIN", transform, label=label,
                                      note=note, params=made, branch=branch)

        new_egi, issued = certify(
            self._current, Act("protocol", rule, tuple(selection or ()), target, insert))
        certificate = from_recording([(issued, self._current, new_egi)], self._current, new_egi)

        i = len(self._steps)
        from_id, to_id = self._current_id, f"s{i + 1}"
        params: Dict[str, Any] = {"rule": rule}
        if label is not None:
            params["peirce_label"] = label
        if note is not None:
            params["description"] = note
        if selection is not None:
            params["selection"] = list(selection)
        if insert is not None:
            params["egif_content"] = insert
        if target is not None:
            params["target_area"] = target
        if rule == "DC+":
            enclosed = dc_plus_default_enclosure(self._current, selection, target)
            if enclosed is not None:      # R4: the default names what it enclosed
                params["enclosed_elements"] = enclosed

        annotation = f"{label}: {note}" if (label and note) else note
        self._steps.append(ChainStep(
            step_id=f"step-{i + 1}",
            rule_name=rule,
            from_state_id=from_id,
            to_state_id=to_id,
            parameters=params,
            timestamp=(self._base + timedelta(seconds=i)).isoformat(),
            user_annotation=annotation,
            branch_id=branch,
            rule_version=RULE_VERSION,
            certificate=certificate,
        ))
        self._states[to_id] = new_egi
        self._current_id, self._current = to_id, new_egi
        return self

    def apply_derived(
        self,
        rule_name: str,
        transform: Callable[[RelationalGraphWithCuts], RelationalGraphWithCuts],
        *,
        label: Optional[str] = None,
        note: Optional[str] = None,
        params: Optional[Dict[str, Any]] = None,
        branch: Optional[str] = None,
    ) -> "ProofChain":
        """Apply a *derived* rule and record it as one ``ChainStep``.

        ``transform`` is a callable ``egi -> egi`` that composes primitive rules
        (e.g. ``derived_rules.universal_instantiation``), resolving its own
        locators against the current state.  The resulting state is recorded and
        is authoritative — a derived step is one move at the chain level, and is
        not re-expanded by the six-rule ``replay_step`` path (its sub-steps are
        Dau-formalized but collapsed here for readability, the same way a human
        proof writes "by universal instantiation").

        Use this for moves outside the six base rules (Beta ligature work);
        ``apply`` remains the path for the six primitives.  ``branch`` is the
        same human label ``apply`` takes — a derived line of development (e.g. a
        course of experience) groups and colours in the DAG lens like any other.
        """
        with recording() as seen:
            new_egi = transform(self._current)
        certificate = step_certificate(rule_name, seen, self._current, new_egi)
        i = len(self._steps)
        from_id, to_id = self._current_id, f"s{i + 1}"
        p: Dict[str, Any] = {"rule": rule_name, "derived": True}
        if label is not None:
            p["peirce_label"] = label
        if note is not None:
            p["description"] = note
        if params:
            p.update(params)
        annotation = f"{label}: {note}" if (label and note) else note
        self._steps.append(ChainStep(
            step_id=f"step-{i + 1}",
            rule_name=rule_name,
            from_state_id=from_id,
            to_state_id=to_id,
            parameters=p,
            timestamp=(self._base + timedelta(seconds=i)).isoformat(),
            user_annotation=annotation,
            branch_id=branch,
            rule_version=RULE_VERSION,
            certificate=certificate,
        ))
        self._states[to_id] = new_egi
        self._current_id, self._current = to_id, new_egi
        return self

    def to_chain(self) -> TransformationChain:
        """The accumulated chain."""
        return TransformationChain(
            initial_state_id=self._initial_id,
            steps=list(self._steps),
            states=dict(self._states),
        )

    def to_uod(
        self,
        *,
        uod_id: str,
        name: str,
        description: str,
        category: UoDCategory = UoDCategory.THEOREM_PROOF,
        created: Optional[datetime] = None,
    ) -> Tuple[TransformationChain, UniverseOfDiscourse]:
        """Package the chain with a UoD whose ``current_egi`` is the
        conclusion — ready for ``TomosService.save_uod_with_chain``."""
        when = created or datetime(2026, 6, 3, tzinfo=timezone.utc)
        meta = UoDMetadata(
            uod_id=uod_id,
            uod_type=UoDType.HISTORICAL,
            name=name,
            description=description,
            category=category,
            created=when,
            last_modified=when,
        )
        uod = UniverseOfDiscourse(metadata=meta, current_egi=self._current)
        return self.to_chain(), uod


__all__ = ["ProofChain", "apply_rule", "replay_step", "step_certificate"]
