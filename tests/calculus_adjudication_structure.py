"""Adjudication of the structure layer and the core's dominating-nodes check
(spec 2026-09-10 §5.2, §6; Task 7). The sibling of calculus_adjudication.

Not a test. It classifies every failing structure instance into its ledger
entry by mechanism, measures the figures the entries' reasons state, and on
request rewrites those entries' instance lists (other layers' entries are kept):

    uv run python tests/calculus_adjudication_structure.py               # figures only (default mode)
    uv run python tests/calculus_adjudication_structure.py --write       # + rewrite the ledger
    uv run python tests/calculus_adjudication_structure.py --exhaustive  # figures in the exhaustive mode

It walks calculus_run.records(mode) and classifies through calculus_classifiers;
--write replaces this script's entries' instance lists by kind (default) or their
pinned counts by kind (--exhaustive). The core-dominating and corpus-egi entries
are default-mode only (the core check runs on tier A at the default bounds; the
corpus guard on every tier-B source, which no mode changes).

Figures, per entry ("moves" = candidate moves, "keys" = distinct instance keys):
  illegal              moves legal() judges illegal (structure then checks EGI-hood and maps only)
  not_judged           moves legal() does not judge (label egi-only: EGI-hood and maps only)
  in_refusal_entry     keys that are also instances of the named refusal entry
  non_egi              the engine's result violates dominating nodes (Def 12.5)
  sound                G ⊨ G′ at domain sizes 1–2 (exhaustive where tuple bits <= 12, else 256 samples)
  equivalent           G ⊨ G′ and G′ ⊨ G at those sizes
  equivalent_to_dau    G′ (engine) ≡ G′ (Dau's result) at those sizes
Core dominating nodes: tier-A graphs, those with a line reaching into a cut, the
disagreements, and a hand-built non-EGI the core accepts.
Corpus graphs (corpus-egi): every tier-B source — UoD current graphs and chain
states — and, for each that is not an EGI, its Def 12.5 violating pairs and vertices.
"""
from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

for _p in (Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent / "src"):
    if str(_p) not in sys.path:     # run as a script, not under pytest's pythonpath
        sys.path.insert(0, str(_p))

from calculus_adjudication import P  # noqa: E402
from calculus_classifiers import classify as _classify  # noqa: E402
from calculus_classifiers import failure_kind  # noqa: E402
from calculus_enum import DEFAULT_BOUNDS, dominating_violations, tier_a, tier_b_sources  # noqa: E402
from dau_kernel import _g  # noqa: E402
from calculus_layers import structure  # noqa: E402
from calculus_ledger import LEDGER, refresh_reasons, update_ledger  # noqa: E402
from calculus_run import records  # noqa: E402
from egif_parser_dau import parse_egif  # noqa: E402
from tarski import dominating_nodes  # noqa: E402

LAYERS_OWNED = ("structure", "core-dominating", "corpus-egi")

# id -> (layer, rule, reason). Figures quoted are this script's, in the default mode.
REASONS = {
    # Task 8 retired core-has-dominating-nodes-inverted: _context_dominates now
    # walks outward from its first argument, so has_dominating_nodes tests Dau's
    # ctx(e) ≤ ctx(v) (Def 12.5, p.123) and agrees with tarski.dominating_nodes
    # on every tier-A graph. The layer stays owned and core_figures below still
    # measures it, so a regression is measured rather than merely absent.
    # Task 10 retired corpus-graph-not-an-egi: bfo_core held the generic vertex
    # v_x26 and colore_field v_zero and v_one, each in one cut while edges in
    # sibling cuts used them, so neither stored graph dominated its own edges
    # (Def 12.5, p.123) and neither was an EGI — which is why their round trips
    # failed: generating and re-parsing repaired them. Each vertex was hoisted
    # to the least common area of its uses (tools/repair_non_egi_corpus_graphs.py),
    # the reading every parser already applies. Not an inert renaming: every
    # vertex moved is generic, so placement would be meaning — had there been a
    # meaning, which for a non-EGI there was not. The layer stays owned and
    # corpus_figures below still measures every tier-B source, so a stored
    # non-EGI is measured rather than merely absent.
    "dc-plus-result-not-an-egi": ("structure", "DC+",
        P + "The structure half of refusal entry dc-plus-strands-a-vertex, the same mechanism: "
        "given a selection holding a vertex but not all of its edges, the engine wraps the vertex "
        "in the double cut and leaves its edges outside, so the result violates Dau Def 12.5 "
        "(p.123: ctx(e) ≤ ctx(v)) and is not an EGI (Def 15.2 double cuts, p.162, 164, yield EGIs). "
        "Measured by calculus_adjudication_structure: 297 moves in 288 keys, every one judged "
        "illegal by legal(), every result non-EGI, and the 288 keys are exactly that refusal "
        "entry's instances (in_refusal_entry). Coupled: the two entries must shrink together "
        "when the engine is fixed. "
        "In the exhaustive mode (calculus_adjudication_structure --exhaustive): 15,652 moves in "
        "15,022 keys, every result non-EGI — the refusal entry's 14,954 keys and 68 more, all "
        "tier B: DC+ moves on quotation-bearing graphs that touch the apparatus, which legal() "
        "does not judge (not_judged), so the refusal layer counts them without scoring them."),
    # Retired 2026-11-26 (the conformance arc's Phase 3, item 2):
    # era-also-erases-the-vertex-it-isolates. ERA of an edge now removes the
    # edge only (Def 15.2, p.163: V^(e) := V); the vertex it isolates is erased
    # by its own rule, VERTEX_ERA or CONSTANT_EXISTENCE.
    # Retired 2026-11-26 (the conformance arc's Phase 3, item 4):
    # it-plus-auto-closes-a-vertex-selection. ITPlusInteraction closed a vertex
    # selection over the vertex's same-area edges and IterationRule copied the
    # closure. The selection is iterated as named now (Def 15.2, p.162-164: the
    # subgraph need not be closed; the author's ruling R12) and the closure is
    # offered instead (StepResult.proposed_selection).
    # Retired 2026-11-26 (the conformance arc's Phase 3, item 3):
    # it-plus-reuses-a-selected-vertex-in-a-deeper-context. IterationRule
    # copies every vertex of the subgraph (Def 15.2, p.164), whatever the
    # target; the join it performed is derived_rules.iterate_and_join.
}


def classify(rec, detail):
    """The structure entry claiming this failure (calculus_classifiers.STRUCTURE)."""
    return _classify("structure", rec, detail)


def measure(rec, eid, c: Counter, refusal_keys):
    g, m, h = rec.g, rec.move, rec.outcome.result
    if eid == "dc-plus-result-not-an-egi":
        c["illegal"] += rec.verdict is False
        c["not_judged"] += rec.verdict is None
        c["non_egi"] += not dominating_nodes(h)
        if refusal_keys is not None:
            c["in_refusal_entry"] += rec.key in refusal_keys["dc-plus-strands-a-vertex"]
        return


def _refusal_keys():
    out = defaultdict(set)
    for e in json.loads(LEDGER.read_text())["entries"]:
        out[e["id"]] = {k for ks in e["instances"].values() for k in ks}
    return out


def adjudicate(mode_name):
    """Returns (entry id -> kind -> keys, entry id -> figures, unclassified).
    in_refusal_entry compares with the refusal entries' DEFAULT instance lists,
    so it is measured in the default mode only."""
    refusal_keys = _refusal_keys() if mode_name == "default" else None
    found, figs, unclassified = defaultdict(lambda: defaultdict(set)), defaultdict(Counter), []
    for rec, _ in records(mode_name):
        detail = structure(rec, {})[1]
        if detail is None:
            continue
        eid = classify(rec, detail)
        if eid is None:
            unclassified.append((rec.key, detail))
            continue
        found[eid][failure_kind("structure", detail)].add(rec.key)
        figs[eid]["moves"] += 1
        figs[eid][f"tier_{rec.tier}"] += 1
        measure(rec, eid, figs[eid], refusal_keys)
    if mode_name == "default":
        # Both guards' entries were retired (Tasks 8 and 10), so neither id has a
        # reason any more and filing into one would abort --write with "classified
        # into entries with no reason". They keep running: a disagreement here is
        # a NEW failure, reported unclassified — someone decides what it is before
        # anything is written.
        for gname, g in tier_a(DEFAULT_BOUNDS).graphs:
            if g.has_dominating_nodes() != dominating_nodes(g):
                unclassified.append((f"A|{gname}|graph",
                                     f"core has_dominating_nodes={g.has_dominating_nodes()}, "
                                     f"Def 12.5 (p.123) says {dominating_nodes(g)}"))
        for name, g in tier_b_sources(include_chains=True):
            if not dominating_nodes(g):
                unclassified.append((f"B|{name}|graph",
                                     "stored corpus graph is not an EGI (Def 12.5, p.123)"))
    for eid in figs:
        figs[eid]["keys"] = len(set().union(*found[eid].values()))
    return found, figs, unclassified


def corpus_figures():
    c, lines = Counter(), []
    for name, g in tier_b_sources(include_chains=True):
        c["sources"] += 1
        c["chain_states" if not name.endswith(":current") else "current_graphs"] += 1
        bad = dominating_violations(g)
        if bad:
            c["not_an_egi"] += 1
            c["not_an_egi_chain_states"] += not name.endswith(":current")
            lines.append(f"{name}: {len(bad)} edge-vertex pairs on {len({v for _, v in bad})} vertex(es)")
    return c, lines


def core_figures(bounds) -> Counter:
    c = Counter()
    for _, g in tier_a(bounds).graphs:
        c["graphs"] += 1
        c["line_into_a_cut"] += any(g.get_context(v) != g.get_context(e)
                                    for e, s in g.nu.items() for v in s)
        c["disagree"] += g.has_dominating_nodes() != dominating_nodes(g)
    h = parse_egif("(P *x) ~[ ]")          # move the vertex into the cut: not an EGI
    v, cut = next(iter(h.V)).id, next(iter(h.Cut)).id
    area = {k: set(s) for k, s in h.area.items()}
    area[h.sheet].discard(v)
    area[cut].add(v)
    # Task 10: the core enforces Def 12.5 at construction, so it refuses to build it.
    try:
        _g(h, V=h.V, E=h.E, nu=h.nu, Cut=h.Cut, area=area, rel=h.rel)
        c["hand_non_egi_core_refuses"] = 0
    except ValueError as exc:
        c["hand_non_egi_core_refuses"] = int("Dominating nodes violated (Def 12.5)" in str(exc))
    return c


def main(argv):
    if "--reasons" in argv:
        print(f"refreshed {refresh_reasons(LAYERS_OWNED, REASONS)} structure/core/corpus reason(s)")
        return
    mode = "exhaustive" if "--exhaustive" in argv else "default"
    print(f"mode={mode}")
    found, figs, unclassified = adjudicate(mode)
    print("core-dominating-nodes  " + " ".join(
        f"{k}={v}" for k, v in sorted(core_figures(DEFAULT_BOUNDS).items())))
    c, lines = corpus_figures()
    print("corpus-graph-not-an-egi  " + " ".join(f"{k}={v}" for k, v in sorted(c.items())))
    for line in lines:
        print("    " + line)
    for eid in sorted(figs):
        print(f"{eid:54s} " + " ".join(f"{k}={v}" for k, v in sorted(figs[eid].items())))
    for k, d in unclassified[:20]:
        print("UNCLASSIFIED", k, d)
    if unclassified:
        raise SystemExit(f"{len(unclassified)} unclassified failure(s)")
    if "--write" in argv:
        update_ledger(LAYERS_OWNED, REASONS, mode, found)
        print(f"wrote this script's entries for mode {mode!r}: "
              f"{sum(len(ks) for kinds in found.values() for ks in kinds.values())} keys in {len(found)} entries")


if __name__ == "__main__":
    main(sys.argv[1:])
