"""What the workshop's Iterate and Deiterate perform — Peirce's moves, kept in
Dau's steps (the author's rulings R23 and R24, 2026-11-30; calculus-conformance
specification §3.3q and §7).

Dau's one iteration copies every vertex of its subgraph (Def 15.2, p.164), so
the copy of ``(P x)`` is ``(P y)`` on a line of its own; and a subgraph holds
the vertices of its edges (Def 12.10, p.132), so ink hooked onto a line it does
not hold is no copy one deiteration erases. Peirce draws the copy on the same
line of identity (4.506; Dau §14.2), which at the level of instances is several
steps — a proof being a sequence of rules of the calculus *and* transformation
rules for ligatures (Def 15.3, p.165). Arisbe has those sequences as the derived
rules ``ITERATE_AND_JOIN`` and ``DEITERATE_JOINED`` (``derived_rules``).

This module says which of the two a button press is, and performs the derived
one. It decides; it scribes nothing itself — every step goes through the door
(``calculus_certify``) inside the derived rule and is certified there.

* **IT−** (R24). Where the protocol's own deiteration takes the candidate, it
  is one IT− and this module stands aside. Where the protocol refuses because
  the candidate hooks a line it does not hold, DEITERATE_JOINED is performed.
  Any other refusal stands.
* **IT+** (R23). A line the selection names is copied; a line it does not name
  stays shared. So an edge named alone is copied onto the line it hooks, and an
  edge named together with its line brings a line of its own — the selection
  taken as named, which is ruling R12 read at the level of the drawing. Asked
  for by ``iteration_form="separate"``, Dau's one iteration is performed as it
  always was. That reading of R23 was this module's; the author confirmed it
  on 2026-11-30.

One press is one recorded step, under the derived rule's name, with the steps
it amounts to in ``parameters["derivation"]`` and in its certificate. A press
that amounts to a single rule is recorded under that rule's own name.

Not on the calculus map: it calls the protocol and the derived rules and
changes neither.
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Sequence, Tuple

from calculus_certify import previewing, recording
from derived_rules import deiterate_joined, iterate_and_join
from egi_core_dau import RelationalGraphWithCuts
from formal_transformation_rules import DeiterationRule
from proof_authoring import step_certificate
from rule_interaction import advance_interaction, begin_interaction
from subgraph_closure_validator import SubgraphClosureValidator, top_elements

JOINED, SEPARATE = "joined", "separate"
FORMS = (JOINED, SEPARATE)

# What the two derived rules are called where a user reads them.
NAMES = {
    "ITERATE_AND_JOIN": "Iterate along the line",
    "DEITERATE_JOINED": "Deiterate along the line",
}


class GestureRefused(ValueError):
    """The press names something the workshop does not perform."""


@dataclass(frozen=True)
class Performed:
    """One press, performed: the graph, the rule it is recorded under, the
    steps it amounts to, its certificate and the parameters to store."""
    rule_name: str
    result_egi: RelationalGraphWithCuts
    derivation: Tuple[str, ...]
    certificate: Optional[Dict[str, Any]]
    parameters: Dict[str, Any]


def iteration_form(parameters: Dict[str, Any]) -> str:
    """``joined`` unless the request names another form; an unknown form is
    refused rather than read as one of the two."""
    form = parameters.get("iteration_form") or JOINED
    if form not in FORMS:
        raise GestureRefused(
            f"Unknown iteration form {form!r}: '{JOINED}' keeps the copy on the "
            f"lines it hooks, '{SEPARATE}' is Dau's one iteration, the copy on "
            f"lines of its own.")
    return form


def _first_refusal(rule: str, egi: RelationalGraphWithCuts, selection: Sequence[str]):
    """The protocol's answer to the selection alone: ``None`` where it takes
    it, else its message."""
    step = advance_interaction(begin_interaction(rule, egi), list(selection))
    return None if step.valid else (step.message or "refused")


def shared_lines(egi: RelationalGraphWithCuts, selection: Sequence[str]) -> List[str]:
    """The lines an iteration of ``selection`` leaves shared: the vertices of
    the selection's own area that copied ink hooks and the selection does not
    name. A line that is named is copied."""
    tops = top_elements(egi, frozenset(selection))
    if not tops:
        return []
    areas = {egi.get_context(x) for x in tops}
    if len(areas) != 1:
        return []
    (source,) = areas
    inside, stack = set(tops), list(tops)
    while stack:
        for nested in egi.area.get(stack.pop(), ()):
            if nested not in inside:
                inside.add(nested)
                stack.append(nested)
    hooked = {v for e in inside if e in egi.nu for v in egi.nu[e]
              if egi.get_context(v) == source}
    return sorted(hooked - set(tops))


def _reaches(egi: RelationalGraphWithCuts, source: str, target: Optional[str]) -> bool:
    """Is ``target`` the area ``source`` or one it encloses? (Def 15.2, p.164:
    a subgraph is iterated into a context c ≤ ctx(G₀).)"""
    if target is None or (target != egi.sheet and target not in {c.id for c in egi.Cut}):
        return False
    area = target
    while True:
        if area == source:
            return True
        if area == egi.sheet:
            return False
        area = egi.get_context(area)


def _plan(rule: str, egi: RelationalGraphWithCuts, parameters: Dict[str, Any]):
    """``(derived rule, transform, stored parameters)`` where the press is a
    derived rule's, else ``None`` — the protocol's own walk is then the move,
    refusals included."""
    selection = list(parameters.get("selected_elements") or ())
    if not selection:
        return None

    if rule == "IT-":
        refusal = _first_refusal("IT-", egi, selection)
        if refusal is None or "DEITERATE_JOINED" not in refusal:
            return None
        return ("DEITERATE_JOINED",
                lambda g: deiterate_joined(g, selection),
                {"selection": selection})

    if rule == "IT+":
        if iteration_form(parameters) == SEPARATE:
            return None
        refusal = _first_refusal("IT+", egi, selection)
        if refusal is not None and "ITERATE_AND_JOIN" not in refusal:
            return None
        joins = shared_lines(egi, selection)
        if refusal is None and not joins:
            return None           # nothing stays shared: Dau's one iteration
        tops = sorted(top_elements(egi, frozenset(selection)))
        target = parameters.get("target_area")
        source = egi.get_context(tops[0])
        if not _reaches(egi, source, target):
            raise GestureRefused(
                "Iteration copies into the selection's own area or one that area "
                "encloses (Dau Def 15.2, p.164); the destination named is neither.")
        return ("ITERATE_AND_JOIN",
                lambda g: iterate_and_join(g, tops, target, joins=joins),
                {"selection": tops, "target_area": target, "joins": joins})

    return None


def perform(rule: str, egi: RelationalGraphWithCuts,
            parameters: Dict[str, Any]) -> Optional[Performed]:
    """Perform the press where it is a derived rule's, and return it; ``None``
    where the protocol's own walk is the move.

    Raises ``GestureRefused`` for a press the workshop does not perform, and
    whatever the derived rule raises — ``CalculusViolation`` among them, when
    the kernel rejects a step. Nothing is stored here: the caller records the
    step, or discards the result where it only asked."""
    planned = _plan(rule, egi, parameters)
    if planned is None:
        return None
    derived, transform, stored = planned
    with recording() as seen:
        result, derivation = transform(egi)
    derivation = tuple(derivation)
    rule_name = derivation[0] if len(derivation) == 1 else derived
    certificate = step_certificate(rule_name, seen, egi, result)
    kept = dict(parameters)
    if len(derivation) > 1:
        kept.update(stored, rule=derived, derived=True, derivation=list(derivation))
    return Performed(rule_name, result, derivation, certificate, kept)


def preview(rule: str, egi: RelationalGraphWithCuts,
            parameters: Dict[str, Any]) -> Optional[Performed]:
    """What ``perform`` would do, asked and not done: the same code runs and
    its result is the caller's to throw away. The door tallies every step as a
    dry run (``calculus_certify.previewing``), so a question is not counted
    among the moves that were made."""
    with previewing():
        return perform(rule, egi, parameters)


def label(rule_name: str, derivation: Sequence[str]) -> str:
    """What the button will do, said before it is pressed. Empty for a press
    that is one rule: the button's own name already says it."""
    count = len(derivation)
    if rule_name == "DEITERATE_JOINED":
        return (f"Deiterates along the line of identity: one move, recorded as "
                f"{count} steps of Dau's calculus.")
    if rule_name == "ITERATE_AND_JOIN":
        return (f"Iterates along the line of identity — the copy stays on the "
                f"line it hooks: one move, recorded as {count} steps of Dau's "
                f"calculus.")
    return ""


def describe(rule_name: str, derivation: Sequence[str]) -> Dict[str, Any]:
    """The press as the workshop page is told of it."""
    return {"records": rule_name, "steps": list(derivation),
            "label": label(rule_name, derivation)}


def originals_on_the_line(egi: RelationalGraphWithCuts,
                          selection: Sequence[str]) -> List[str]:
    """The original a candidate hooked onto a shared line is a copy of — what
    the workshop highlights as the reason the deiteration is licensed. Empty
    where there is none."""
    tops = top_elements(egi, frozenset(selection))
    if not tops:
        return []
    areas = {egi.get_context(x) for x in tops}
    if len(areas) != 1:
        return []
    named = SubgraphClosureValidator(egi).named_by(frozenset(selection))
    found = DeiterationRule().find_originals(egi, named, next(iter(areas)), joined=True)
    return sorted(found[0][1]) if found else []


__all__ = [
    "FORMS", "GestureRefused", "JOINED", "NAMES", "Performed", "SEPARATE", "describe",
    "iteration_form", "label", "originals_on_the_line", "perform", "preview",
    "shared_lines",
]
