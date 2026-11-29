"""Mechanism classifiers for the ledger (spec 2026-09-10 §6; Task 10 ruling 1).

A ledger entry names a *classifier*: a predicate over (record, failure detail)
that decides membership by mechanism rather than by instance key. The default
mode still lists instances (they are few); a mode too large to list —
exhaustive — is ledgered by a pinned count of distinct instance keys per
(entry, kind). The *kind* (``failure_kind``) is pinned beside the count, so a
failure that stays inside its mechanism but flips kind (INCOMPLETE → SEVERE,
NOT AN EQUIVALENCE → UNSOUND) moves one count down and another up, and fails.

Within a layer the predicates are mutually exclusive by construction; the
ledger check refuses a failure two entries claim. The adjudication scripts
(``tests/calculus_adjudication*.py``) classify through this module, so the
instance lists they write and the counts the run checks come from one place.
"""
from __future__ import annotations

from typing import Callable, Dict, Tuple

from tarski import dominating_nodes

Pred = Callable[[object, str], bool]


# -- kinds --------------------------------------------------------------------

_SINGLE_KIND = {"core-dominating": "DISAGREE", "differential": "DISAGREE",
                "corpus-egi": "NOT AN EGI"}


def _structure_tag(clause: str) -> str:
    if "not an EGI" in clause:
        return "NOT AN EGI"
    if "licensed change" in clause:
        return "DIFFERS"
    return "MAPS:" + clause.split()[0]          # alphabet / rho / sort / quotation


def failure_kind(layer: str, detail: str) -> str:
    """What sort of failure a detail line reports, per layer."""
    if layer == "refusal":
        return detail.split()[0]                # SEVERE / INCOMPLETE / CRASH
    if layer == "soundness":
        return "UNSOUND" if detail.startswith("UNSOUND") else "NOT AN EQUIVALENCE"
    if layer == "structure":
        return "+".join(sorted({_structure_tag(c) for c in detail.split("; ")}))
    return _SINGLE_KIND[layer]


def erased_constants(g, h) -> list:
    """Constant vertices of g that h no longer has."""
    kept = {v.id for v in h.V}
    return [v for v in g.V if v.label and v.id not in kept]


def moved_join(rec) -> bool:
    """MOVE_BRANCHES re-hooked exactly the identity edge joining the two selected vertices."""
    g, h = rec.g, rec.outcome.result
    changed = [e for e in g.nu if h.nu.get(e) != g.nu[e]]
    return len(changed) == 1 and g.rel[changed[0]] == "=" and \
        set(g.nu[changed[0]]) == set(rec.move.selection)


def join_deeper_than_its_vertices(g, sel) -> bool:
    """Some identity edge joining two selected vertices sits in a context
    deeper than a vertex it joins, so the two are not Θ-related through it
    (Def 24.9, p.267: ctx(e_i) = ctx(v_{i+1}))."""
    S = set(sel)
    return any(g.rel[e] == "=" and len(seq) == 2 and set(seq) <= S
               and any(g.get_context(e) != g.get_context(v) for v in seq)
               for e, seq in g.nu.items())


# -- refusal ------------------------------------------------------------------

def _rule(r, name) -> bool:
    return r.move.rule == name


REFUSAL: Dict[str, Pred] = {
    # Lemma 16.2 (p.170) extends a ligature at any vertex — "Let a EGI be given
    # with a vertex v", with no requirement that v already lie on one, a lone
    # vertex being a ligature of one. The engine demands an existing identity
    # connection, so it refuses what the lemma licenses. Visible only since the
    # rule gained a legal() oracle (2026-09-20); before that every one of these
    # sat unscored in a `not judged: underdetermined` bucket.
    "extend-ligature-wants-an-existing-ligature":
        lambda r, d: _rule(r, "EXTEND_LIGATURE") and not r.outcome.applied
        and "existing ligature" in (r.outcome.message or ""),
    # Retired 2026-11-27 (Phase 3, item 8): heavy-dot-negative-only. HEAVY_DOT
    # inserts an isolated vertex in any context, as Def 15.2 (p.162, 163) says.
    # Retired 2026-11-26 (the conformance arc's Phase 3, item 1), with the
    # soundness half below: vertex-era-positive-only and
    # vertex-era-erases-a-line-with-its-edges. Both described an engine with no
    # vertex-erasure entry point, where ERA stood in for it — refusing negative
    # contexts and erasing a vertex's edges along with it. VERTEX_ERA is now a
    # rule of its own (formal_transformation_rules.VertexErasureRule): any
    # context, an isolated vertex only.
    # Retired 2026-11-26 (Phase 3, item 4): era-auto-closes-a-vertex-selection.
    # ERA refuses a vertex named without all its edges and offers the closure.
    # Retired 2026-11-27 (Phase 3, item 6): the four entries
    # <rule>-refuses-a-cut-named-with-its-contents, for ERA, IT+, IT- and DC+.
    # A cut names everything in it (Def 12.10, p.132), and every rule now
    # reads a selection through subgraph_closure_validator.top_elements, so a
    # cut named with some of its contents is the cut. The eight tier-A IT-
    # moves that entry held are same-context deiterations and are now found
    # by it-minus-strictly-enclosing-only, which is what they always were.
    # Retired 2026-11-26 (Phase 3, item 2), with the structure entry below:
    # era-closure-drags-a-quoting-name and era-also-erases-the-vertex-it-isolates.
    # Both described one closure — ERA of an edge adding each vertex the
    # erasure would isolate. ERA now takes the edge alone (Def 15.2, p.163).
    # Retired 2026-11-28 (Phase 3, item 10): move-branches-tries-one-direction-only.
    # MOVE_BRANCHES asks both vertices for a hook Lemma 16.1 lets move
    # (ligature_manipulation_rules.MoveBranchesAlongLigatureRule._move_to_make).
    # Retired 2026-11-27 (Phase 3, item 7): it-minus-strictly-enclosing-only.
    # IT- looks for the original in the candidate's own area as well as in
    # those enclosing it (Def 15.2, p.162, 164), the two sharing no element.
    # Retired 2026-11-28 (the author's ruling R13, "conform"):
    # it-minus-source-vertex-is-the-line-the-candidate-shares. The 42 tier-A
    # moves it held were candidates the kernel matched hook by hook, letting a
    # candidate's vertex stand for a line the candidate's own edge also hooks.
    # The kernel now wants what one iteration inserts — every vertex of the
    # source's own context copied (Def 15.2, p.164) — so it refuses them as
    # the engine always did, and the ledger is empty.
    "dc-plus-strands-a-vertex":
        lambda r, d: _rule(r, "DC+") and r.outcome.applied and not dominating_nodes(r.outcome.result),
    # Retired 2026-11-27 (Phase 3, item 5): dc-plus-ignores-target. The
    # protocol's DC+ refuses a spot that is not the subject's own area.
    # Retired 2026-11-27 (Phase 3, item 9): ins-edge-has-no-entry-point. An edge
    # is inserted onto existing vertices by INS_EDGE, a rule of its own
    # (formal_transformation_rules.EdgeInsertionRule).
}


# -- structure ----------------------------------------------------------------

# Retired 2026-11-26 (the conformance arc's Phase 3, item 4):
# it-plus-auto-closes-a-vertex-selection. The protocol's IT+ iterates the
# selection as named now — a vertex without its edges is copied as a vertex
# (Def 15.2, p.162-164; the author's ruling R12) — and offers the closure
# instead of taking it.

# Retired 2026-11-26 (the conformance arc's Phase 3, item 3):
# it-plus-reuses-a-selected-vertex-in-a-deeper-context. IterationRule copies
# every vertex of the subgraph now (Def 15.2, p.164), whatever the target; the
# reuse it performed is derived_rules.iterate_and_join, a recorded sequence.


STRUCTURE: Dict[str, Pred] = {
    "dc-plus-result-not-an-egi":
        lambda r, d: _rule(r, "DC+") and not dominating_nodes(r.outcome.result),
}


# -- soundness ----------------------------------------------------------------

SOUNDNESS: Dict[str, Pred] = {
    # vertex-era-erases-a-line-not-an-equivalence retired 2026-11-26 with its
    # refusal half (see REFUSAL): a vertex with edges is no longer erased.
    # Task 7 retired four ligature entries — merge-vertices-erases-a-constant-vertex,
    # retract-ligature-erases-a-constant-vertex,
    # move-branches-moves-the-identity-edge-it-moves-along and
    # ligature-rules-take-a-join-deeper-than-its-vertices — with the engine
    # conditions that make their mechanisms unreachable: Lemma 16.3 (p.171) /
    # Def 16.4 (p.172) place the whole ligature, edges included, in ONE
    # context; Def 24.10 (p.268-270) keeps these rules off constant vertices;
    # Lemma 16.1 (p.167-169) moves only a hook the join survives. The
    # measurement helpers above (erased_constants, moved_join,
    # join_deeper_than_its_vertices) stay: the adjudication script still
    # measures with them, so a regression is measured, not merely absent.
}


CLASSIFIERS: Dict[str, Dict[str, Pred]] = {
    "refusal": REFUSAL, "structure": STRUCTURE, "soundness": SOUNDNESS,
}


def claims(layer: str, rec, detail: str) -> Tuple[str, ...]:
    """Every entry of ``layer`` whose classifier claims this failure (exclusive
    by construction: more than one is itself reported by the ledger check)."""
    return tuple(eid for eid, pred in CLASSIFIERS.get(layer, {}).items() if pred(rec, detail))


def classify(layer: str, rec, detail: str):
    """The one entry claiming this failure, or None; two claims are an error."""
    found = claims(layer, rec, detail)
    if len(found) > 1:
        raise ValueError(f"{rec.key}: claimed by {found}")
    return found[0] if found else None
