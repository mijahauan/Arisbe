"""Graph enumeration for the calculus property suite.

Spec: docs/superpowers/specs/2026-09-10-calculus-property-suite-design.md §3.
Tier A builds every small graph directly with the core's constructors, never
from a linear form, so no linear form's blind spots are inherited. Tier B
gathers the corpus as used. Every count is returned so a caller can pin it.
"""
from __future__ import annotations

import functools
import hashlib
import itertools
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple

from frozendict import frozendict

import eg_navigation as nav
from canonical_signature import compute_canonical_signatures
from dau_kernel import all_areas, ancestors, edges_on  # noqa: F401  (re-exported)
from egi_core_dau import Cut, Edge, RelationalGraphWithCuts, Vertex

G = RelationalGraphWithCuts
TOMOS = Path(__file__).resolve().parent.parent / "tomos"

# Above this many elements a key collision is counted as a duplicate without
# an isomorphism search (same_graph does not finish on sumo_upper).
SAME_GRAPH_CEILING = 150


@dataclass(frozen=True)
class Bounds:
    max_cuts: int = 2
    max_edges: int = 3
    max_generics: int = 2
    constants: Tuple[str, ...] = ("a", "b")
    max_constant_spots: int = 2
    max_elements: int = 7
    relations: Tuple[Tuple[str, int], ...] = (("p", 0), ("P", 1), ("=", 2), ("R", 2), ("T", 3))


# Measured in Task 1 Step 6; the decision rule is written there.
DEFAULT_BOUNDS = Bounds(max_cuts=2, max_edges=2, max_generics=1, constants=("a", "b"),
                        max_constant_spots=2, max_elements=3,
                        relations=(("p", 0), ("P", 1), ("=", 2), ("T", 3)))
EXHAUSTIVE_BOUNDS = Bounds(max_elements=4)

REQUIRED_SHAPES = frozenset({
    "empty_cut", "zero_arity", "ternary", "identity_edge", "two_names",
    "unnormalized_constant", "line_above_uses", "isolated_vertex",
})


# -- area helpers -------------------------------------------------------------

# all_areas, ancestors and edges_on are the kernel's since 2026-11-25; they are
# imported above and re-exported here, where the suite has always found them.

def lca(g: G, areas: Iterable[str]) -> str:
    """The innermost context enclosing every area given."""
    chains = [ancestors(g, a) for a in areas]
    common = set(chains[0]).intersection(*map(set, chains[1:]))
    return next(a for a in chains[0] if a in common)


def line_above_uses(g: G, vid: str) -> bool:
    """A vertex placed strictly outside the least common area of its edges."""
    uses = edges_on(g, vid)
    if not uses:
        return False
    return g.get_context(vid) != lca(g, [g.get_context(e) for e in uses])


def dominating_violations(g: G) -> List[Tuple[str, str]]:
    """The (edge, vertex) pairs breaking Dau Def 12.5 (p.123): ctx(e) <= ctx(v)
    fails — the edge sits outside the context of a vertex it hooks."""
    return sorted((e, v) for e, seq in g.nu.items() for v in set(seq)
                  if g.get_context(v) not in ancestors(g, g.get_context(e)))


def shapes(g: G) -> FrozenSet[str]:
    out = set()
    if any(not g.area.get(c.id) for c in g.Cut):
        out.add("empty_cut")
    if any(len(g.nu[e.id]) == 0 for e in g.E):
        out.add("zero_arity")
    if any(len(g.nu[e.id]) == 3 for e in g.E):
        out.add("ternary")
    if any(g.rel[e.id] == "=" for e in g.E):
        out.add("identity_edge")
    labels = [v.label for v in g.V if not v.is_generic]
    if len(set(labels)) >= 2:
        out.add("two_names")
    if len(labels) != len(set(labels)):
        out.add("unnormalized_constant")
    if any(v.is_generic and line_above_uses(g, v.id) for v in g.V):
        out.add("line_above_uses")
    if any(not edges_on(g, v.id) for v in g.V):
        out.add("isolated_vertex")
    return frozenset(out)


# -- canonical key and de-duplication ----------------------------------------

def graph_key(g: G) -> str:
    """A UUID-independent key. Equal keys do NOT prove isomorphism (the
    signature is a Weisfeiler-Leman refinement, not a complete invariant), so
    ``dedupe`` confirms within a bucket with ``same_graph``."""
    vs, es, cs = compute_canonical_signatures(g)
    sheet = sorted(
        ("V" if x in vs else "E" if x in es else "C", repr(vs.get(x) or es.get(x) or cs.get(x)))
        for x in g.area.get(g.sheet, frozenset())
    )
    payload = repr((sorted(map(repr, vs.values())), sorted(map(repr, es.values())),
                    sorted(map(repr, cs.values())), sheet))
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


def _size(g: G) -> int:
    return len(g.V) + len(g.E) + len(g.Cut)


def dedupe(named: Iterable[Tuple[str, G]]) -> Tuple[List[Tuple[str, G]], int, int]:
    """Keep one representative per isomorphism class.

    Returns (kept, duplicates, duplicates_by_key_only). Tier-A graphs are
    keyed ``<graph_key>#<index in bucket>``; a tier-B graph keeps its source name.
    """
    buckets: Dict[str, List[G]] = {}
    kept: List[Tuple[str, G]] = []
    dups = key_only = 0
    for name, g in named:
        k = graph_key(g)
        bucket = buckets.setdefault(k, [])
        hit = False
        for h in bucket:
            if _size(g) > SAME_GRAPH_CEILING:
                key_only += 1
                hit = True
                break
            if nav.same_graph(g, h):
                hit = True
                break
        if hit:
            dups += 1
            continue
        bucket.append(g)
        kept.append((name if name else f"{k}#{len(bucket) - 1}", g))
    return kept, dups, key_only


# -- tier A -------------------------------------------------------------------

def _cut_trees(max_cuts: int) -> List[Dict[str, str]]:
    """Every tree of at most two cuts under the sheet, as child -> parent."""
    if max_cuts > 2:
        raise ValueError("cut trees are enumerated for at most two cuts")
    trees = [{}]
    if max_cuts >= 1:
        trees.append({"c1": "S"})
    if max_cuts >= 2:
        trees += [{"c1": "S", "c2": "S"}, {"c1": "S", "c2": "c1"}]
    return trees


def _chain(parent: Dict[str, str], area: str) -> List[str]:
    out = [area]
    while area != "S":
        area = parent[area]
        out.append(area)
    return out


def build(parent: Dict[str, str], vertices: Sequence[Tuple[Optional[str], str]],
          edges: Sequence[Tuple[str, Tuple[int, ...], str]]) -> G:
    """Construct directly: sheet ``S``, cuts ``c1..``, vertices ``v1..``, edges ``e1..``."""
    area: Dict[str, set] = {a: set() for a in ["S", *parent]}
    for c, p in parent.items():
        area[p].add(c)
    V = []
    for i, (label, a) in enumerate(vertices, 1):
        vid = f"v{i}"
        V.append(Vertex(vid) if label is None else Vertex(vid, label=label, is_generic=False))
        area[a].add(vid)
    E, nu, rel = [], {}, {}
    for j, (name, args, a) in enumerate(edges, 1):
        eid = f"e{j}"
        E.append(Edge(eid))
        nu[eid] = tuple(f"v{k + 1}" for k in args)
        rel[eid] = name
        area[a].add(eid)
    return G(V=frozenset(V), E=frozenset(E), nu=frozendict(nu), sheet="S",
             Cut=frozenset(Cut(c) for c in parent),
             area=frozendict({k: frozenset(v) for k, v in area.items()}),
             rel=frozendict(rel))


@dataclass
class TierAReport:
    bounds: Bounds
    built: int = 0
    refused_by_core: int = 0
    duplicates: int = 0
    graphs: List[Tuple[str, G]] = field(default_factory=list)

    def extent(self) -> Dict[str, int]:
        return {"built": self.built, "refused_by_core": self.refused_by_core,
                "duplicates": self.duplicates, "kept": len(self.graphs)}


def _raw(b: Bounds):
    kinds: List[Optional[str]] = [None, *b.constants]
    for parent in _cut_trees(b.max_cuts):
        areas = ["S", *parent]
        options = [(k, a) for k in kinds for a in areas]
        for nv in range(0, b.max_generics + b.max_constant_spots + 1):
            for vs in itertools.combinations_with_replacement(options, nv):
                if sum(1 for k, _ in vs if k is None) > b.max_generics:
                    continue
                if sum(1 for k, _ in vs if k is not None) > b.max_constant_spots:
                    continue
                if len(parent) + nv > b.max_elements:
                    continue
                edge_opts = [
                    (name, args, a)
                    for name, ar in b.relations
                    for args in itertools.product(range(nv), repeat=ar)
                    for a in areas
                    # dominating nodes (Dau Def 12.5): ctx(e) <= ctx(v)
                    if all(vs[k][1] in _chain(parent, a) for k in args)
                ]
                room = b.max_elements - len(parent) - nv
                for ne in range(0, min(b.max_edges, room) + 1):
                    for es in itertools.combinations_with_replacement(edge_opts, ne):
                        yield parent, vs, es


@functools.lru_cache(maxsize=None)
def tier_a(bounds: Bounds = DEFAULT_BOUNDS) -> TierAReport:
    report = TierAReport(bounds)
    built: List[Tuple[str, G]] = []
    for parent, vs, es in _raw(bounds):
        report.built += 1
        try:
            built.append(("", build(parent, vs, es)))
        except ValueError:
            report.refused_by_core += 1
    report.graphs, report.duplicates, _ = dedupe(built)
    return report


# -- tier B -------------------------------------------------------------------

@dataclass
class TierBReport:
    sources: int = 0
    duplicates: int = 0
    key_only: int = 0
    graphs: List[Tuple[str, G]] = field(default_factory=list)

    def extent(self) -> Dict[str, int]:
        return {"sources": self.sources, "duplicates": self.duplicates,
                "duplicates_by_key_only": self.key_only, "kept": len(self.graphs)}


@functools.lru_cache(maxsize=None)
def tier_b_sources(include_chains: bool = True) -> Tuple[Tuple[str, G], ...]:
    """Every corpus UoD's current graph and, if asked, every state of every
    saved chain, named ``<uod>:current`` / ``<uod>:<state id>`` — before
    de-duplication, so a guard can hold every one of them to account."""
    from tomos_service import TomosService
    svc = TomosService(TOMOS)
    named: List[Tuple[str, G]] = []
    for entry in svc.list_uods():
        uid = entry["uod_id"]
        named.append((f"{uid}:current", svc.load_uod(uid, attest=False).current_egi))
        chain = svc.load_chain(uid) if include_chains else None
        if chain:
            named += [(f"{uid}:{sid}", g) for sid, g in sorted(chain.states.items())]
    return tuple(named)


@functools.lru_cache(maxsize=None)
def tier_b(include_chains: bool = True) -> TierBReport:
    """Every corpus UoD's current graph, and every state of every saved chain."""
    named = tier_b_sources(include_chains)
    report = TierBReport(sources=len(named))
    report.graphs, report.duplicates, report.key_only = dedupe(named)
    return report


# -- tier S -------------------------------------------------------------------

# The stress tier (spec 2026-09-12 §3.2): hand-chosen shapes beyond tier A's
# bounds, the ones that stress the rules Dau states. Every graph here was named
# by the final whole-branch review of the property suite.
#
# The bound the tier must clear is tier A's: at most 3 elements by default, 4 at
# exhaustive, at most 2 cuts. ``edge-insertion-target`` is the spec's
# ``*x ~[ ]`` (Dau p.163: an edge may be inserted in a negative context onto
# vertices already there) grown past that bound — as written it is two elements
# and tier A enumerates it already, so it stressed nothing. It keeps the shape
# that matters (an empty NEGATIVE cut, depth 1) and adds a second line, so an
# inserted edge has two distinguishable lines outside the cut to hook onto.
STRESS: Tuple[Tuple[str, str], ...] = (
    ("scroll-with-a-line", "*x ~[ (P x) ~[ (Q x) ] ]"),
    ("deiteration-across-two-cuts", "*x (P x) ~[ ~[ (P x) ] ]"),
    ("arguments-swapped", "*x *y (R x y) ~[ (R y x) ]"),
    ("theta-linked-copy", "*x *y (P x) ~[ (= x y) (P y) ]"),
    ("name-against-name", '(Q "a") (Q "b") ~[ (P "b") ] ~[ ~[ (P "a") ] ]'),
    ("edge-insertion-target", "*x *y (P x) (Q y) ~[ ]"),
    # The positive MOVE_BRANCHES exercise, added 2026-09-18 after the exhaustive
    # run found the rule unsound on two corpus chain states. Until then the suite
    # had NO graph in the default mode where MOVE_BRANCHES applies at all, which
    # is how the defect survived a whole fix arc: a rule whose every move is
    # refused is a rule nothing is measuring.
    #
    # Here Θ genuinely holds (Def 15.1, p.161): x and y sit in one context and
    # the identity edge joining them sits in that same context, so clause 3's
    # ctx(e_i) = ctx(v_{i+1}) is satisfied. MOVE_BRANCHES applies, legal() judges
    # it legal, and the move is an equivalence — `(= x y) (P x) (Q y)` becomes
    # `(= x y) (P y) (Q y)`, which says the same because x = y is asserted.
    #
    # Note what theta-linked-copy above is NOT: its identity edge lies inside the
    # cut while its vertices lie outside it, so Θ fails and the rule now refuses
    # it. Its move used to look meaning-preserving only because both hooked
    # relations were `P`; break that symmetry — `*x *y (P x) (Q y) ~[ (= x y) ]`
    # — and the same move is unsound. It is `group_identity:s3`'s shape, not a
    # lawful move, and it must not be cited as one.
    ("theta-in-one-context", "*x *y (= x y) (P x) (Q y)"),
    # Added 2026-11-29, when the kernel began building the Chapter 16 results.
    # A ligature {x, y} on the sheet and a third line joined to it only under a
    # cut: six elements, past tier A. The engine's rearrangement of {x, y} took
    # the whole identity component and scribed u = x on the sheet — true became
    # false on a two-element structure — and the kernel, holding the rule to
    # counts, accepted it. No tier held the shape, so no layer saw it.
    ("identity-under-a-cut-beside-a-ligature", "*x *y *u (= x y) ~[ (= x u) ]"),
    # A ligature of three vertices, each carrying a hook: five elements of
    # ligature alone. Tier A's ligatures have two vertices, where a path and a
    # star are one shape and every choice of the vertex kept is one choice.
    ("three-vertex-ligature", "*x *y *z (= x y) (= y z) (P x) (Q y) (R z)"),
    # A ligature {x, y} one of whose vertices carries an identity loop under a
    # cut: five elements. The loop is no edge of the ligature (ctx(f) = c for
    # f ∈ F, p.171), so the ligature may be retracted and rearranged; the engine
    # refused both until 2026-11-29, and no tier held the shape to say so.
    ("ligature-with-a-loop-under-a-cut", "*x *y (= x y) ~[ (= x x) ]"),
)


def _parity(depth: int) -> G:
    """``~[ ~[ ~[ (p) ] ] ]`` and one deeper: nesting past tier A's two-cut
    bound, so a rule's polarity reading is exercised at depth 3 and 4.

    Built directly, not parsed: EGIF has no syntax for a 0-ary relation (the
    same reason INS_CATALOGUE offers none, and REQUIRED_SHAPES names
    ``zero_arity`` as a shape only direct construction reaches), so the spec's
    own example is not a linear form. Depth alone is the point, and a 0-ary
    edge keeps the graph to cuts plus one edge — no line of identity crossing
    the cuts to confound the polarity reading."""
    parent = {f"c{i}": (f"c{i - 1}" if i > 1 else "S") for i in range(1, depth + 1)}
    return build(parent, [], [("p", (), f"c{depth}")])


def _alphabet_and_quotation() -> G:
    """The one stress shape no linear form carries: a sorted quoting name and a
    quotation oval, so the structure layer's maps clause is exercised at a tier
    that is not the corpus. The isolated vertex is the quoting name and the cut
    is its oval.

    It was named for a *declared* alphabet, which it used to set directly
    because the parser left the field None, and it also set a rho of all-None.
    Since 2026-09-24 the core derives both from the ink and discards anything
    passed, so that `replace` had become a no-op and is gone; the ink is
    untouched, so every pinned tier-S count is unaffected by its removal. The
    name is kept — it is pinned by `test_calculus_enum` and appears in three
    pinned extents — but what this graph carries for the maps clause is the
    sort and the quotation, which is what it always really carried. The rho
    half of that clause is exercised by every constant-bearing graph in tiers
    A and B, which is most of them."""
    from egif_parser_dau import parse_egif

    g = parse_egif("[*z] ~[ (P *x) ]")
    used = {v for e in g.nu for v in g.nu[e]}
    quoting_name = next(v.id for v in g.V if v.id not in used)
    oval = next(c.id for c in g.Cut)
    return g.with_quotation_binding(quoting_name, oval, sort_name="proposition")


@functools.lru_cache(maxsize=None)
def tier_s() -> List[Tuple[str, G]]:
    """The stress tier: the parseable shapes, plus the three no linear form
    carries (parity at depth 3 and 4, and the maps-bearing graph)."""
    from egif_parser_dau import parse_egif
    out = [(name, parse_egif(text)) for name, text in STRESS]
    out += [("parity-depth-3", _parity(3)), ("parity-depth-4", _parity(4)),
            ("alphabet-and-quotation", _alphabet_and_quotation())]
    return sorted(out)
