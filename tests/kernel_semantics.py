"""The kernel walked alone: every result it licenses, built by its own
constructors and evaluated over finite structures. Test support for
``tests/test_kernel_semantics.py``; nothing here applies a rule through the
engine.

The graphs, the candidate moves, the tier-B budget and the semantics budget
are the calculus suite's (``calculus_run``, ``calculus_rules``), and the
evaluation is its soundness check (``calculus_layers.soundness``), handed a
record whose "result" is a graph the kernel built.
"""
from __future__ import annotations

import functools
import itertools
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterator, List, Tuple

import dau_kernel
from calculus_apply import Outcome
from calculus_layers import soundness
from calculus_ledger import instance_key
from calculus_rules import GENERATORS, moves
from calculus_run import ENGINE_PATTERN_CEILING, MODES, Mode, Record, _tiers, graphs_for
from canonical_signature import compute_canonical_signatures
from dau_kernel import ACCEPTED, Move, check_step, expand, legal

# Lemma 16.2 (p.172) licenses any network of fresh vertices and identity edges
# joined to v. These are the ones walked: (fresh vertices, links), a link
# naming its ends by number, 0 being v. The engine builds the sixth.
EXTENSIONS: Tuple[Tuple[int, Tuple[Tuple[int, int], ...]], ...] = (
    (0, ((0, 0),)),                       # V′ = ∅: a loop on v
    (1, ((0, 1),)),
    (1, ((1, 0),)),
    (1, ((0, 1), (0, 1))),
    (1, ((0, 1), (1, 1))),
    (2, ((0, 1), (1, 2))),
    (2, ((0, 1), (0, 2))),
    (2, ((0, 1), (1, 2), (2, 0))),
)


def _path(n):
    return tuple((k, k + 1) for k in range(n - 1))


def _star(n):
    return tuple((k, 0) for k in range(1, n))


def rearrangements(g, m: Move) -> Iterator:
    """Def 16.4 (p.174) licenses any connected ligature in place of (W, F).
    These are the ones walked: W′ as small as the names allow, the size of W,
    and one vertex larger; joined as a path, a star, and a path turned round;
    the hooks all on the first vertex, all on the last, and dealt out in turn."""
    W = tuple(dict.fromkeys(m.selection))
    c = g.get_context(W[0])
    F = set(dau_kernel._ligature_edges(g, W, c))
    names = sorted(str(dau_kernel._constant_of(g, w)) for w in W if dau_kernel._named(g, w))
    standing = [(e, i) for e in sorted(g.nu) if e not in F
                for i, x in enumerate(g.nu[e]) if x in W]
    for size in sorted({max(1, len(names)), len(W), len(W) + 1}):
        new = names + [None] * (size - len(names))
        for links in dict.fromkeys((_path(size), _star(size), tuple((b, a) for a, b in _path(size)))):
            for place in (lambda k: 0, lambda k: size - 1, lambda k: k % size):
                hooks = {hook: place(k) for k, hook in enumerate(standing)}
                yield dau_kernel.rearrange_ligature(g, W, new, links, hooks)


def forms(g, m: Move) -> Tuple[List, List[str]]:
    """(the licensed results walked, what could not be built and why)."""
    if m.rule == "EXTEND_LIGATURE":
        shaped = [dau_kernel.extend_ligature(g, m.selection[0], n, links) for n, links in EXTENSIONS]
    elif m.rule == "REARRANGE_LIGATURE":
        shaped = list(rearrangements(g, m))
    else:
        try:
            return list(dau_kernel.acceptable(g, m) or ()), []
        except ValueError:
            return [], ["not-judged"]
    # A family's member is what the kernel itself accepts as one.
    kept = [h for h in shaped if check_step(g, m, h).status == ACCEPTED]
    return kept, ["catalogue-shape-rejected"] * (len(shaped) - len(kept))


@dataclass
class Walk:
    counts: Counter = field(default_factory=Counter)        # tier:rule:label
    not_built: Counter = field(default_factory=Counter)     # tier:rule:why
    failures: List[Tuple[str, str]] = field(default_factory=list)


def walk_graphs(mode: Mode, tier: str, graphs) -> Walk:
    result = Walk()
    budget = None if tier in ("A", "S") else mode.tier_b_budget
    units_only = tier == "B" and mode.tier_b == "current-units"
    for gname, g in graphs:
        sigs = compute_canonical_signatures(g)
        cache: dict = {"_sem": mode.sem}
        for name in GENERATORS:
            gen = moves(name, g, tier, units_only=units_only)
            ceiling = ENGINE_PATTERN_CEILING.get(name)
            for m in (gen if budget is None else itertools.islice(gen, budget)):
                if ceiling is not None and len(expand(g, m.selection)) > ceiling:
                    continue                        # the suite's own ceiling, kept
                verdict, why = legal(g, m)
                if verdict is not True:
                    continue
                built, missing = forms(g, m)
                for reason in missing:
                    result.not_built[f"{tier}:{m.rule}:{reason}"] += 1
                key = instance_key(tier, gname, g, m, sigs)
                for k, h in enumerate(built):
                    rec = Record(tier, gname, g, m, key, Outcome(True, h, ""), True, why)
                    label, detail = soundness(rec, cache)
                    result.counts[f"{tier}:{label}"] += 1
                    if detail is not None:
                        result.failures.append((f"{key}#form{k}", detail))
    return result


@functools.lru_cache(maxsize=None)
def walk(mode_name: str) -> Walk:
    mode = MODES[mode_name]
    total = Walk()
    for tier in _tiers(mode):
        part = walk_graphs(mode, tier, graphs_for(mode, tier))
        total.counts.update(part.counts)
        total.not_built.update(part.not_built)
        total.failures.extend(part.failures)
    return total
