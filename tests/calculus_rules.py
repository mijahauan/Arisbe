"""The engine entry point for each of Dau's rules, and the moves that try them
(spec 2026-09-10 §1a.2–§1a.4, §3.3).

The rule table itself — name, citation, direction, whether ``legal`` judges it —
is the kernel's (``src/dau_kernel.py``), with ``legal`` and the licensed results;
they were this module's until 2026-11-25. What stays here is the suite's own:
which entry point performs each rule, or None, and every candidate move. This
module still must never import the rule modules — see calculus_apply for that.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Iterator, List, Optional, Tuple

from calculus_enum import all_areas, ancestors, edges_on
from dau_kernel import RULE_TABLE, Move, completed, elements, expand, positive, tops
from egi_core_dau import RelationalGraphWithCuts

G = RelationalGraphWithCuts


@dataclass(frozen=True)
class DauRule:
    name: str
    cite: str
    direction: str          # "one-way" | "equivalence"
    engine: Optional[str]   # "protocol:X" | "engine:X" | "ligature:X" | "split" | "merge" | None
    judged: bool            # is refusal agreement judged by legal()?


# A rule absent from this map has no entry point at all.
ENGINE = {
    "ERA": "protocol:ERA",
    "INS": "protocol:INS",
    "INS_EDGE": "engine:INS_EDGE",
    "IT+": "protocol:IT+",
    "ITERATE_VERTEX": "engine:ITERATE_VERTEX",
    "ORIENT_IDENTITY": "engine:ORIENT_IDENTITY",
    "IT-": "protocol:IT-",
    "DC+": "protocol:DC+",
    "DC-": "protocol:DC-",
    "VERTEX_INS": "engine:HEAVY_DOT",
    "VERTEX_ERA": "engine:VERTEX_ERA",
    "CONSTANT_EXISTENCE": "engine:CONSTANT_EXISTENCE",
    "CONSTANT_IDENTITY": "engine:CONSTANT_IDENTITY",
    "MOVE_BRANCHES": "ligature:MOVE_BRANCHES",
    "EXTEND_LIGATURE": "ligature:EXTEND_LIGATURE",
    "RETRACT_LIGATURE": "ligature:RETRACT_LIGATURE",
    "REARRANGE_LIGATURE": "ligature:REARRANGE_LIGATURE",
    "SPLIT_VERTEX": "split",
    "MERGE_VERTICES": "merge",
}
assert set(ENGINE) <= {r.name for r in RULE_TABLE}, "an entry point names no Dau rule"

DAU_RULES: Tuple[DauRule, ...] = tuple(
    DauRule(r.name, r.cite, r.direction, ENGINE.get(r.name), r.judged) for r in RULE_TABLE)
RULES = {r.name: r for r in DAU_RULES}
IMPLEMENTED = tuple(r for r in DAU_RULES if r.engine)
UNIMPLEMENTED = frozenset(r.name for r in DAU_RULES if r.engine is None)
LIGATURE_RULES = ("MOVE_BRANCHES", "EXTEND_LIGATURE", "RETRACT_LIGATURE", "REARRANGE_LIGATURE")

# What a run enumerates: one generator per implemented rule, and one more for
# IT+ with an identity link (Def 15.2, p.164: the sets W_v). The linked moves
# are IT+ moves — judged, applied and counted as IT+ — but they multiply its
# candidates, so they have a generator, and in tier B a budget, of their own.
LINKED_IT_PLUS = "IT+:linked"
GENERATORS: Tuple[str, ...] = tuple(r.name for r in IMPLEMENTED) + (LINKED_IT_PLUS,)

# Standalone EGIF. EGIF cannot write a 0-ary relation or an isolated constant,
# so INS never offers them (spec §1a.6).
INS_CATALOGUE: Tuple[str, ...] = (
    "~[ ]", "[*x]", "(P *x)", '(P "a")', "(R *x *y)", "~[ (P *x) ]", '(R "a" *x)',
)


# Bare constant names for CONSTANT_EXISTENCE's insertion: "a" is the constant
# tier A builds its graphs from, "k" is one no enumerated graph uses.
CONSTANT_CATALOGUE: Tuple[str, ...] = ("a", "k")


def _subsets(xs, lo=0, hi=None):
    hi = len(xs) if hi is None else min(hi, len(xs))
    for k in range(lo, hi + 1):
        yield from itertools.combinations(xs, k)


def units(g: G) -> List[Tuple[str, ...]]:
    """Each edge; each cut; each vertex with its edges; each non-empty area's contents."""
    out = [(e,) for e in sorted(g.nu)]
    out += [(c,) for c in sorted(c.id for c in g.Cut)]
    out += [tuple(sorted({v, *edges_on(g, v)})) for v in sorted(v.id for v in g.V)]
    out += [tuple(sorted(g.area[a])) for a in all_areas(g) if g.area.get(a)]
    return list(dict.fromkeys(out))


def _selections(g: G, tier: str, lo: int, units_only: bool):
    if tier in ("A", "S"):
        # Tier S is hand-chosen and small, so it is enumerated exhaustively as
        # tier A is: every subset of the elements, not just the units.
        yield from _subsets(elements(g), lo)
        return
    seen = set()
    first = [()] if lo == 0 else []
    rest = [u for u in units(g) if len(u) >= lo]
    if not units_only:
        rest += list(_subsets(elements(g), max(lo, 1), 2))
    for s in first + rest:
        if s not in seen:
            seen.add(s)
            yield s


def moves(rule: str, g: G, tier: str, units_only: bool = False) -> Iterator[Move]:
    """Every candidate application of ``rule`` to ``g`` — legal or not."""
    areas = all_areas(g)
    sels = lambda lo: _selections(g, tier, lo, units_only)  # noqa: E731
    if rule in ("ERA", "IT-", "DC-"):
        for s in sels(1):
            yield Move(rule, s)
    elif rule == "DC+":
        for s in sels(0):
            for a in areas:
                yield Move(rule, s, a)
    elif rule == "IT+":
        for s in sels(1):
            for a in areas:
                yield Move(rule, s, a)
    elif rule == LINKED_IT_PLUS:
        # One link per move: the copy of a vertex of the generated subgraph
        # standing in the selection's own context, joined to a vertex in the
        # target — Θ-related to it or not, so the refusals are tried too.
        vertices = {v.id for v in g.V}
        for s in sels(1):
            X = expand(g, s)
            contexts = {g.get_context(x) for x in tops(g, X)}
            if len(contexts) != 1:
                continue
            (c0,) = contexts
            own = sorted(x for x in completed(g, s) if x in vertices and g.get_context(x) == c0)
            for a in areas:
                for v in own:
                    for w in sorted(x for x in g.area.get(a, ()) if x in vertices):
                        yield Move("IT+", s, a, links=((v, w),))
    elif rule == "ORIENT_IDENTITY":
        # Def 12.14 (p.137): every edge is offered, an identity edge or not, and
        # every vertex, so the rule's refusals are measured with its moves.
        for x in sorted(g.nu) + sorted(v.id for v in g.V):
            yield Move(rule, (x,))
    elif rule == "ITERATE_VERTEX":
        # The second iteration clause (p.162): every vertex, into every
        # context — the sheet included, which is no cut and must be refused.
        for x in sorted(v.id for v in g.V):
            for a in areas:
                yield Move(rule, (x,), a)
    elif rule == "INS":
        for a in areas:
            for c in INS_CATALOGUE:
                yield Move(rule, (), a, c)
    elif rule == "INS_EDGE":
        # Dau p.163: an edge inserted into a negative context onto vertices
        # already present. The selection is the edge's vertices in argument
        # order and the content its relation name. Every area and every
        # vertex is offered, in scope or not: one hook first, then each
        # ordered pair — a vertex with itself included — as a binary relation,
        # and each unordered pair as an identity edge. (Until 2026-11-27 the
        # content was an EGIF edge on the host's bound label, which only
        # tier S's parsed graphs carry, and only legal candidates were offered:
        # the generator existed to count a gap, and nothing performed the move.)
        vs = sorted(v.id for v in g.V)
        for a in areas:
            for v in vs:
                yield Move(rule, (v,), a, "P")
        for a in areas:
            for v in vs:
                for w in vs:
                    yield Move(rule, (v, w), a, "R")
                    if v < w:
                        yield Move(rule, (v, w), a, "=")
    elif rule == "VERTEX_INS":
        for a in areas:
            yield Move(rule, (), a)
    elif rule == "VERTEX_ERA":
        # Dau's vertex rule is about vertices, so only vertices are offered:
        # isolated or not, generic or carrying a constant.
        for x in sorted(v.id for v in g.V):
            yield Move(rule, (x,))
    elif rule == "CONSTANT_EXISTENCE":
        # Def 24.10 (p.269), both directions: every vertex offered for erasure
        # (generic, constant, isolated or not), and into every context a
        # constant the graph may already use and one it cannot.
        for x in sorted(v.id for v in g.V):
            yield Move(rule, (x,))
        for a in areas:
            for name in CONSTANT_CATALOGUE:
                yield Move(rule, (), a, name)
    elif rule == "CONSTANT_IDENTITY":
        # Def 24.10 (p.269): every identity link offered for erasure; every
        # pair of vertices offered for linking, in every context. Pairs sharing
        # a constant come first, so a budgeted tier reaches the moves the rule
        # is about before the ones it must refuse.
        for e in sorted(g.nu):
            if g.rel[e] == "=":
                yield Move(rule, (e,))
        label = {v.id: (None if v.is_generic else v.label) for v in g.V}
        pairs = sorted(itertools.combinations(sorted(label), 2),
                       key=lambda p: not (label[p[0]] is not None and label[p[0]] == label[p[1]]))
        for v, w in pairs:
            for a in areas:
                yield Move(rule, (v, w), a)
    elif rule in LIGATURE_RULES:
        # Task 7: the engine's choice of vertex within the selection (the one
        # kept, or moved from) is now a function of the graph — its canonical
        # signature — not of the order the selection arrives in, so a selection
        # is ONE candidate. Enumerating both orders tested nothing the engine
        # could still tell apart.
        # Up to three elements on tiers A and S since 2026-11-29, so a ligature
        # of three vertices is offered whole; the corpus keeps two — its graphs
        # are large and its candidates budgeted.
        for s in _subsets(elements(g), 1, 3 if tier in ("A", "S") else 2):
            for a in areas:
                yield Move(rule, s, a)
    elif rule == "SPLIT_VERTEX":
        # Only Def 16.6's domain: ctx(v) >= c >= ctx(e_k) for every moved hook.
        for v in sorted(x.id for x in g.V):
            hooks = [(e, i) for e in edges_on(g, v) for i, w in enumerate(g.nu[e]) if w == v]
            for hs in _subsets(hooks, 1):
                for a in areas:
                    if g.get_context(v) in ancestors(g, a) and all(
                            a in ancestors(g, g.get_context(e)) for e, _ in hs):
                        yield Move(rule, (v,), a, hooks=hs)
    elif rule == "MERGE_VERTICES":
        # Def 16.6 merging (p.174): e = (v1, v2) with ctx(v1) >= ctx(e) = ctx(v2); v2 into v1.
        for e in sorted(g.nu):
            if g.rel[e] == "=" and len(g.nu[e]) == 2:
                for v1, v2 in (g.nu[e], g.nu[e][::-1]):
                    if g.get_context(v2) == g.get_context(e) and \
                            g.get_context(v1) in ancestors(g, g.get_context(e)) and v1 != v2:
                        yield Move(rule, (v1, v2, e))
    else:
        raise KeyError(f"no move generator for {rule}")
