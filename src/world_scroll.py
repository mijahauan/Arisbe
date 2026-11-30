"""**The standing world-scroll — where M resides** (M_RESIDENCE_AND_THE_VALIDITY_DISCIPLINE
§3–§4 established the polarity shift; §9 — ratified 2026-07-16 — relocated M's
*elements* to cells at even depth).

Under the validity discipline nothing contingent stands at depth 0: the sheet is
the world's level, and it carries only what the calculus itself delivers. A domain
model M is what the players have **agreed functions as true in that context** — so
its elements reside in **cut-wrapped cells at level 2, siblings of the hold**::

    sheet:  ~[   ~[ facts · laws … ]   ~[ facts … ]   ~[ ]   ]
             │    └ a CELL: level 2,    └ another      └ a HOLD: empty
             │      POSITIVE — M's content lives here
             └ W: the world-scroll (level 1, negative)

The outer negation is vacuously true so long as **one empty cut** stands among its
contents, so the standing structure asserts nothing ("correspondence, not truth"
untouched). Empty cuts are one kind — the committal register — whether they are
the original hold or the emptied husk of a retracted cell (a *scar*: visible,
audit-legible, structurally indistinguishable from the hold, per verdict D3).

**Recognition is structural, never annotational** — the boundary that does logical
work must be drawn (the honest-picture principle). An annotation may *point*; only
ink decides.

**How M changes here** (the §9 asymmetry — the fallibilist pole):

* enlargement — :func:`enlarge_m`: **INS of a closed cell** ``~[ content ]`` into
  W (insertion is sound in a negative context) — one licensed move; each admitted
  batch is its own cell (verdict D2);
* retraction — :func:`retract_from_m`: **ERA inside a cell** (erasure is sound in
  a positive context, Dau's theorem) — one licensed move; the emptied husk stands;
  refutation-driven retraction and disuse-driven fading are the *same* move,
  distinguished by the step's recorded disposition (surprise vs entropy);
* full replacement — :func:`withdraw_and_resupply`: the rare case (a husk is a cut
  at odd depth, not ERA-licensed) — world-withdrawal, the ERA·DC+·INS triple.

**Reading M back** — :func:`m_view`: every consumer of M's content (oracle,
materializer, theory query, render) reads the **union of the cells' interiors**
when the residence is present and falls back to the sheet when it is not, so
bare sheet-level graphs (inline test fixtures, proposals) keep working unchanged.
Verdict semantics are untouched: the episode was always "given M, then G".

A corollary worth naming: from the blank sheet, **DC+ alone creates the empty
residence** ``~[ ~[ ] ]`` (W + hold, zero cells) — the arena of
``contest_context`` *is* the residence, and every supply after that is an
INS-of-cell. Construction is fully rule-licensed.

Additive, geometry-free, unprotected; every licensed move is an ordinary Dau rule
applied through ``proof_authoring.apply_rule`` — or, for the join of an
individual's two lines after an admission or a discharge, through
``derived_rules.join_constant_lines``, whose steps are Dau's constant rules
and the checked merge.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from frozendict import frozendict

import eg_navigation as nav
from contest_context import open_arena, posit, Arena
from egi_core_dau import (
    Edge,
    ElementID,
    RelationalGraphWithCuts,
    create_cut,
    create_empty_graph,
)
from egif_generator_dau import generate_egif
from egif_parser_dau import parse_egif
from proof_authoring import apply_rule


@dataclass(frozen=True)
class WorldScroll:
    """The standing residence M lives in: ``cut_id`` is W (level 1, negative);
    ``cell_ids`` are the non-empty child cuts (level 2, positive — M's content
    lives in their interiors); ``hold_ids`` are the empty child cuts (the
    committal register: the hold and any scars, one kind per verdict D3)."""

    cut_id: ElementID
    hold_ids: Tuple[ElementID, ...]
    cell_ids: Tuple[ElementID, ...]

    @property
    def hold_id(self) -> ElementID:
        """The first empty cut — kept for callers that name *the* hold; under
        D3 every empty cut keeps the vacuity equally."""
        return self.hold_ids[0]


# ---------------------------------------------------------------------------
# recognition
# ---------------------------------------------------------------------------

def find_world_scroll(egi: RelationalGraphWithCuts) -> Optional[WorldScroll]:
    """Recognize the standing residence, structurally.

    Matches iff the sheet's area holds **exactly one cut W and no edges**
    (isolated sheet vertices are tolerated — bare "something exists" is
    depth-0-legal per the inventory theorem), and W's area holds **only cuts
    and lines of identity, at least one cut empty**: the empty ones are
    holds/scars (vacuity), the non-empty ones are M's cells. A W-level *edge*
    is still not the shape — an assertion standing at level 1 is the retired
    residence, left visible rather than misread — and the reader falls back to
    the sheet.

    **W-level vertices are admitted (2026-09-08, author's ruling.)** When one
    individual is mentioned in two cells, those mentions are one line of
    identity, and a line between two areas traverses their least common area —
    which for two cells is W itself. So a shared individual *must* put a vertex
    at W-level; refusing the shape there would make the residence and the line
    of identity contradict each other. What the inventory was guarding against
    is contingent **assertion** at level 1, and a bare line asserts nothing:
    ``is_ligature_closed`` still requires every such line to stay inside W, and
    the sheet-level rule is unchanged.

    Found when the EGIF parser began placing constants at their least common
    area: ``~[ ~[ ] ~[ (swan "Ciel") ] ~[ (white "Ciel") ] ]`` puts Ciel's line
    at W, and recognition failed on a graph that is plainly the residence.
    """
    sheet_cuts = nav.child_cuts(egi, egi.sheet)
    if len(sheet_cuts) != 1:
        return None
    if nav.child_edges(egi, egi.sheet):
        return None
    w = sheet_cuts[0]
    if nav.child_edges(egi, w):
        return None                       # an assertion at level 1 — not the shape
    children = nav.child_cuts(egi, w)
    holds = tuple(c for c in children if not egi.get_area(c))
    cells = tuple(c for c in children if egi.get_area(c))
    if not holds:
        return None                       # no empty cut — the negation would bind
    return WorldScroll(cut_id=w, hold_ids=holds, cell_ids=cells)


def is_ligature_closed(egi: RelationalGraphWithCuts, scroll: WorldScroll) -> bool:
    """No line of identity crosses W's boundary: every vertex used by an edge
    inside W's full context is itself inside it. The withdrawal ERA needs this
    (Dau's for-erasure closure refuses a boundary-crossing cut), so builders
    must keep it and the corpus gate asserts it."""
    inside = set(egi.get_full_context(scroll.cut_id))
    for edge_id in inside:
        if edge_id in egi.nu:
            if any(v not in inside for v in egi.nu[edge_id]):
                return False
    return True


# ---------------------------------------------------------------------------
# reading M
# ---------------------------------------------------------------------------

def m_area(egi: RelationalGraphWithCuts) -> ElementID:
    """The area of the residence: W when the world-scroll is present, else the
    sheet. Under cells there is no *single* area holding M's elements — use
    :func:`m_element_ids` / :func:`m_view` for content; this names the room."""
    scroll = find_world_scroll(egi)
    return scroll.cut_id if scroll else egi.sheet


def m_element_ids(egi: RelationalGraphWithCuts) -> frozenset:
    """The ids of M's own top-level content: the union of the cells' areas when
    the residence is present (holds/scars are chrome of the residence, never
    content), else the sheet's area."""
    scroll = find_world_scroll(egi)
    if scroll is None:
        return egi.get_area(egi.sheet)
    ids: set = set()
    for cell in scroll.cell_ids:
        ids |= set(egi.get_area(cell))
    return frozenset(ids)


def m_view(egi: RelationalGraphWithCuts) -> RelationalGraphWithCuts:
    """**The one shared read primitive.** Identity for a sheet-level M; for a
    resident M, a fresh graph whose sheet holds the union of the cells'
    interiors — element ids preserved (the incremental materializer's rule
    cache and the oracle's provenance key on them), built structurally rather
    than by an EGIF round-trip (relation names like ``Warm-blooded`` must
    survive). Holds and scars are never copied; a law's cut-structure inside a
    cell reads as a sheet-level cut, keeping its Horn shape."""
    scroll = find_world_scroll(egi)
    if scroll is None:
        return egi
    view = create_empty_graph()
    # A line of identity shared between cells lives at W itself — that is the
    # least common area of its mentions, and the residence admits it there
    # (see find_world_scroll). It belongs to M's content as much as the cells
    # do, so copy those lines first: without them a cell's edge would reference
    # a vertex the view never received.
    for vertex in nav.child_vertices(egi, scroll.cut_id):
        v = next((x for x in egi.V if x.id == vertex), None)
        if v is not None:
            view = view.with_vertex_in_context(v, view.sheet)
    # Two passes ACROSS the cells (shells of every cell before any edge): a
    # constant shared between cells is one vertex, so a cell's edge may
    # reference a vertex introduced by a sibling cell or held at W — the copy
    # must be total over those.
    for cell in scroll.cell_ids:
        view = _copy_shell(egi, view, cell, view.sheet)
    for cell in scroll.cell_ids:
        view = _copy_edges(egi, view, cell, view.sheet)
    return _carry_second_order_maps(egi, view)


def _copy_shell(
    src: RelationalGraphWithCuts,
    dst: RelationalGraphWithCuts,
    src_area: ElementID,
    dst_area: ElementID,
    *,
    skip: set = frozenset(),
) -> RelationalGraphWithCuts:
    """The *shell* pass of the id-preserving copy: every vertex and cut of
    ``src_area``'s subtree into ``dst_area`` (no edges yet)."""
    v_by_id = {v.id: v for v in src.V}
    c_by_id = {c.id: c for c in src.Cut}

    def walk(g, s_area, d_area):
        for vid in nav.child_vertices(src, s_area):
            if vid in skip:
                continue
            g = g.with_vertex_in_context(v_by_id[vid], d_area)
        for cid in nav.child_cuts(src, s_area):
            if cid in skip:
                continue
            g = g.with_cut(c_by_id[cid], context_id=d_area)
            g = walk(g, cid, cid)
        return g

    return walk(dst, src_area, dst_area)


def _copy_edges(
    src: RelationalGraphWithCuts,
    dst: RelationalGraphWithCuts,
    src_area: ElementID,
    dst_area: ElementID,
    *,
    skip: set = frozenset(),
) -> RelationalGraphWithCuts:
    """The *edge* pass of the id-preserving copy — run only after every shell
    an edge might reference has been copied."""
    e_by_id = {e.id: e for e in src.E}

    def walk(g, s_area, d_area):
        for eid in nav.child_edges(src, s_area):
            if eid in skip:
                continue
            g = g.with_edge(e_by_id[eid], src.nu[eid], src.rel[eid],
                            context_id=d_area)
        for cid in nav.child_cuts(src, s_area):
            if cid in skip:
                continue
            g = walk(g, cid, cid)
        return g

    return walk(dst, src_area, dst_area)


def _carry_second_order_maps(
    src: RelationalGraphWithCuts, result: RelationalGraphWithCuts
) -> RelationalGraphWithCuts:
    """B-min: carry the source's second-order maps for the copied elements
    (the with_* builders forward the destination's maps; the source's
    entries must ride along explicitly). A quotation entry carries only
    when both its oval and its quoting name landed in the copy — lifting
    an oval's interior alone yields the quoted graph itself, quotation-free."""
    copied_v = {v.id for v in result.V}
    copied_c = {c.id for c in result.Cut}
    new_sort = {
        vid: s
        for vid, s in src.sort.items()
        if vid in copied_v and vid not in result.sort
    }
    new_quot = {
        cid: vid
        for cid, vid in src.quotation.items()
        if cid in copied_c and vid in copied_v and cid not in result.quotation
    }
    if new_sort or new_quot:
        import dataclasses

        result = dataclasses.replace(
            result,
            sort=frozendict({**result.sort, **new_sort}),
            quotation=frozendict({**result.quotation, **new_quot}),
        )
    return result


def _copy_area(
    src: RelationalGraphWithCuts,
    dst: RelationalGraphWithCuts,
    src_area: ElementID,
    dst_area: ElementID,
    *,
    skip: set = frozenset(),
) -> RelationalGraphWithCuts:
    """Recursively copy ``src_area``'s contents into ``dst_area``, preserving
    element ids/objects. Two passes over the area tree: first the *shell*
    (every vertex and cut), then every edge. A well-scoped graph only needs
    vertices copied per-area before its edges, but some imported theories
    (e.g. the OWL pairwise-disjointness expansion, or a relationalised shared
    constant) carry an edge whose vertex sits in a *sibling* cut — the shell
    pass makes the copy total over those too, byte-identical on well-scoped
    graphs (ids and area assignments are preserved either way)."""
    result = _copy_edges(
        src, _copy_shell(src, dst, src_area, dst_area, skip=skip),
        src_area, dst_area, skip=skip)
    return _carry_second_order_maps(src, result)


def _lift_cut(egi: RelationalGraphWithCuts, cut_id: ElementID
              ) -> RelationalGraphWithCuts:
    """The cut's whole subtree as a standalone graph (ids preserved) — the
    local twin of ``quotation_overlay.lift_cut`` (kept here to avoid the
    import cycle; same ``_copy_area`` machinery)."""
    cut = next((c for c in egi.Cut if c.id == cut_id), None)
    if cut is None:
        raise ValueError(f"cut {cut_id!r} is not in the graph")
    view = create_empty_graph()
    view = view.with_cut(cut, context_id=view.sheet)
    return _copy_area(egi, view, cut_id, cut_id)


# ---------------------------------------------------------------------------
# construction and change — every licensed move a Dau rule
# ---------------------------------------------------------------------------

def wrap_m(m: RelationalGraphWithCuts
           ) -> Tuple[RelationalGraphWithCuts, WorldScroll]:
    """**The gapless inbound construction**: from a blank sheet, DC+ opens the
    residence (the empty double cut — W + hold, asserts nothing), and INS posits
    M as **one closed cell** in W's negative area (sound, fenced): the initial
    supply is one admitted batch (verdict D2). Takes M as a sheet-level graph;
    returns the wrapped graph and its scroll.

    Rule-licensed but *not* id-preserving (INS parses fresh); for the
    id-preserving structural adapter use :func:`wrap_state`."""
    m_egif = generate_egif(m).strip()
    g, arena = open_arena(create_empty_graph())
    if m_egif:
        g = posit(g, arena, f"~[ {m_egif} ]")
    scroll = find_world_scroll(g)
    assert scroll is not None, "wrap_m must construct the recognized residence"
    return g, scroll


def wrap_state(egi: RelationalGraphWithCuts
               ) -> Tuple[RelationalGraphWithCuts, WorldScroll]:
    """**The post-hoc adapter**: re-house an existing sheet-level M inside a
    fresh residence *structurally*, preserving every element id (so a chain of
    states wrapped one by one keeps its cross-state identity): DC+ opens W and
    the hold, a fresh cell cut is added beside the hold, and the sheet's
    contents are copied into the cell. Not a rule application — used only to
    retrofit legacy states, and callers must record that honestly
    (``earned: false``)."""
    scroll = find_world_scroll(egi)
    if scroll is not None:
        return egi, scroll
    g, arena = open_arena(create_empty_graph())
    cell = create_cut()
    g = g.with_cut(cell, context_id=arena.arena)
    g = _copy_area(egi, g, egi.sheet, cell.id)
    scroll = find_world_scroll(g)
    assert scroll is not None, "wrap_state must construct the recognized residence"
    return g, scroll


def enlarge_m(egi: RelationalGraphWithCuts, egif: str
              ) -> RelationalGraphWithCuts:
    """**Enlargement — one licensed move.** INS the content as a **closed
    cell** ``~[ content ]`` into W (a negative context, where insertion is
    unconditionally sound): to add to M is to admit another batch of agreed
    content, landing at even depth where retraction will be a licensed ERA.
    The warrant justifies the *choice* (recorded on the chain step, not
    carried by the ink).

    Where the content names an individual M already knows, the new mention is
    joined to the standing line by further licensed steps;
    ``enlarge_m_recorded`` returns them."""
    return enlarge_m_recorded(egi, egif)[0]


def enlarge_m_recorded(egi: RelationalGraphWithCuts, egif: str
                       ) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """``enlarge_m``, with the rules it applied in order: ``INS``, then for
    each individual the content shares with M the steps that join the two
    lines (``_join_admitted_individuals``)."""
    scroll = find_world_scroll(egi)
    if scroll is None:
        raise ValueError(
            "no standing world-scroll to enlarge — M is not resident "
            "(wrap it first: wrap_m / wrap_state)")
    before = {v.id for v in egi.V}
    grown = apply_rule("INS", egi, egif=f"~[ {egif.strip()} ]",
                       target=scroll.cut_id)
    joined, steps = _join_admitted_individuals(grown, before)
    return joined, ["INS", *steps]


def _touchable_constants(egi: RelationalGraphWithCuts) -> Dict[str, List[ElementID]]:
    """Every constant vertex the calculus may join to another, by its name.

    A quotation is mention, not use (B-min): a quoting name, or any vertex
    inside a quotation oval, is left out — never chosen, never joined."""
    quoting_names = set(egi.quotation.values())

    def untouchable(vertex_id: ElementID) -> bool:
        if vertex_id in quoting_names:
            return True
        area = egi.get_context(vertex_id)
        while True:
            if area in egi.quotation:
                return True
            if area == egi.sheet:
                return False
            area = egi.get_context(area)

    by_label: Dict[str, List[ElementID]] = {}
    for v in egi.V:
        if v.is_generic or v.label is None or untouchable(v.id):
            continue
        by_label.setdefault(v.label, []).append(v.id)
    return by_label


def _join_admitted_individuals(
    egi: RelationalGraphWithCuts,
    pre_existing: set,
) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """Tie a newly admitted mention of an individual to the line already standing.

    INS inserts the cell from text, so a constant already known to M arrives as
    a *fresh* vertex: admitting ``(white "Rex")`` beside a standing
    ``(bird "Rex")`` left two Rex lines, one per cell. That is not what the
    ink means — a constant mentioned in several spots is one line of identity —
    and the two-line form does not survive a text round trip, because reading it
    back yields the one line it should have been.

    **What licenses the join.** Each step is one of Dau's rules, applied
    through the door and certified (``derived_rules.join_constant_lines``):
    the *Constant Identity Rule* links two vertices of one name in any context
    both enclose (Def 24.10, p.269), and Def 16.6's merge (p.174) collapses the
    linked pair — the author ruled on 2026-11-25 that it covers two vertices
    carrying one constant. Where the standing line and the new mention sit in
    sibling cells, neither encloses the other, so the *Existence of Constants*
    rule (p.269) first puts a vertex of that name at their least common area
    — W — and both are joined to it.

    Until 2026-11-26 this moved the standing vertex with the data model's own
    constructor, scribed the link the same way, and collapsed the pair with the
    merge that checks nothing: the kernel rejected every one. The graph that
    comes out is the same; the road to it is now Dau's.

    **Which standing line.** A quotation is mention, not use (B-min): a
    quoting name, or any vertex inside a quotation oval, is never chosen and
    never moved. Among the remaining lines of that name the choice is a
    function of the graph — canonical signature, then id — never of the
    iteration order of a set. With none left, the new mention stays its own
    line.

    Returns the graph and the rules applied, in order."""
    from canonical_signature import compute_canonical_signatures
    from derived_rules import join_constant_lines

    standing_by_label: Dict[str, List[ElementID]] = {}
    fresh: List[Tuple[str, ElementID]] = []
    for label, ids in _touchable_constants(egi).items():
        for v_id in ids:
            if v_id in pre_existing:
                standing_by_label.setdefault(label, []).append(v_id)
            else:
                fresh.append((label, v_id))
    fresh.sort()

    standing: Dict[str, ElementID] = {}
    signatures = None
    for label in sorted({label for label, _ in fresh}):
        candidates = standing_by_label.get(label, [])
        if len(candidates) > 1 and signatures is None:
            signatures, _, _ = compute_canonical_signatures(egi)
        if candidates:
            standing[label] = min(
                candidates,
                key=lambda v_id: (repr((signatures or {}).get(v_id)), v_id),
            )

    derivation: List[str] = []
    for label, new_id in fresh:
        anchor = standing.get(label)
        if anchor is None or anchor == new_id:
            continue
        egi, steps, survivor = join_constant_lines(egi, [anchor, new_id], prefer=anchor)
        standing[label] = survivor
        derivation += steps

    return egi, derivation


def retract_from_m(
    egi: RelationalGraphWithCuts,
    *,
    subgraph_egif: Optional[str] = None,
    relation: Optional[str] = None,
    labels: Optional[List[Optional[str]]] = None,
) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """**Retraction — one licensed move** (the §9 fallibilist pole). ERA the
    matching element(s) *inside a cell* — even depth, positive, where erasure
    is sound (Dau's theorem). The emptied husk stands as a scar; the DAG keeps
    the prior state; ERA never denies the utterance.

    Two forms, combinable in one call:

    * ``subgraph_egif`` — a law / negation *cut* inside a cell: the first cell
      child whose lifted subtree is ``same_graph`` to the parsed target is
      erased as a unit (cut closure takes the subtree).
    * ``relation`` (+ optional exact ``labels``) — atom-level: every matching
      cell-level fact is erased, each its own ERA. ERA takes the edge only
      (Def 15.2, p.163), so an argument vertex in the atom's own cell that the
      erasure leaves isolated is then erased by its own rule — ``VERTEX_ERA``
      for a line, ``CONSTANT_EXISTENCE`` for a name (Def 24.10, p.269). A
      shared vertex stays, and so does one standing outside the cell.

    Returns the new graph and the executed derivation (one entry per rule
    application: ``"ERA"``, then one per vertex erased). Raises ``ValueError``
    when nothing matches (a retraction must have something to retract) and
    when an erasure would take more than the matched element (surface it,
    never silently erase more)."""
    from derived_rules import erase_if_isolated

    scroll = find_world_scroll(egi)
    if scroll is None:
        raise ValueError("no standing world-scroll to retract from — M is not resident")
    if subgraph_egif is None and relation is None:
        raise ValueError("retract_from_m needs subgraph_egif and/or relation")

    g = egi
    derivation: List[str] = []

    if subgraph_egif is not None:
        shape = parse_egif(subgraph_egif)
        target_cut = None
        for cell in scroll.cell_ids:
            for cut_id in nav.child_cuts(g, cell):
                try:
                    if nav.same_graph(_lift_cut(g, cut_id), shape):
                        target_cut = cut_id
                        break
                except Exception:
                    continue
            if target_cut:
                break
        if target_cut is None:
            raise ValueError(
                f"no cell-level subgraph matching {subgraph_egif!r} to retract")
        g = apply_rule("ERA", g, selection=[target_cut])
        derivation.append("ERA")
        scroll = find_world_scroll(g)
        if scroll is None:      # cannot happen: ERA inside a cell keeps the shape
            raise ValueError("retraction broke the residence shape — refusing")

    if relation is not None:
        want = tuple(labels) if labels is not None else None
        matches = []
        for e in g.E:
            area = g.get_context(e.id)
            if area not in scroll.cell_ids:
                continue
            if g.rel.get(e.id) != relation:
                continue
            if want is not None:
                got = tuple(g.get_vertex(v).label for v in g.nu.get(e.id, ()))
                if got != want:
                    continue
            matches.append(e.id)
        if not matches:
            raise ValueError(
                f"no cell-level fact {relation}{want if want is not None else ''} "
                "to retract")
        for eid in matches:
            cell = g.get_context(eid)
            args = list(dict.fromkeys(g.nu.get(eid, ())))
            before_ids = ({v.id for v in g.V} | {e.id for e in g.E}
                          | {c.id for c in g.Cut})
            g = apply_rule("ERA", g, selection=[eid])
            after_ids = ({v.id for v in g.V} | {e.id for e in g.E}
                         | {c.id for c in g.Cut})
            if before_ids - after_ids != {eid}:
                raise ValueError(
                    f"retracting {relation} atom {eid} would erase more than the "
                    f"atom ({sorted(before_ids - after_ids - {eid})}); retract "
                    "the wider content explicitly")
            derivation.append("ERA")
            for v in args:      # shared, or standing outside the cell: it stays
                g, rule = erase_if_isolated(g, v, cell)
                if rule:
                    derivation.append(rule)

    return g, derivation


def _fresh_double_cut(egi: RelationalGraphWithCuts, area: ElementID
                      ) -> Tuple[RelationalGraphWithCuts, ElementID, ElementID]:
    """DC+ into ``area``; returns (graph, outer_cut_id, inner_cut_id)."""
    from presentation_ops import cut_parents
    before = {c.id for c in egi.Cut}
    g = apply_rule("DC+", egi, target=area)
    fresh = [c.id for c in g.Cut if c.id not in before]
    parents = cut_parents(g)
    outer = next(c for c in fresh if parents.get(c) == area)
    inner = next(c for c in fresh if c != outer)
    return g, outer, inner


def _find_exhibit(
    egi: RelationalGraphWithCuts,
    scroll: WorldScroll,
    proposal_egif: str,
) -> Tuple[ElementID, ElementID, ElementID, List[ElementID]]:
    """Locate a standing episode exhibit for ``proposal_egif``: a cut in some
    cell's area whose own area holds an empty cut (the rider), a cut whose
    subtree is ``same_graph`` to ``~[ proposal ]`` (the entertained candidate),
    and (possibly) the iterated M′ copies. Returns
    ``(host_cell, outer, rider, copy_ids)`` or raises ``ValueError``."""
    def _matches(c: ElementID, shape) -> bool:
        # a cut whose subtree is not self-contained (an iterated copy's line
        # of identity reaching an outside vertex) simply never matches — the
        # same guard as quotation_overlay.find_cut_matching
        try:
            return nav.same_graph(_lift_cut(egi, c), shape)
        except Exception:
            return False

    shape = parse_egif(f"~[ {proposal_egif.strip()} ]")
    for cell in scroll.cell_ids:
        for outer in nav.child_cuts(egi, cell):
            inner_cuts = nav.child_cuts(egi, outer)
            riders = [c for c in inner_cuts if not egi.get_area(c)]
            cands = [c for c in inner_cuts
                     if egi.get_area(c) and _matches(c, shape)]
            if not riders or not cands:
                continue
            rider, cand = riders[0], cands[0]
            copies = [x for x in egi.get_area(outer)
                      if x not in (rider, cand)
                      and x not in {v.id for v in egi.V}]
            return cell, outer, rider, sorted(copies)
    raise ValueError(
        f"no standing episode exhibit for {proposal_egif!r} — entertain it first")


def entertain_episode(
    egi: RelationalGraphWithCuts, proposal_egif: str, *,
    cell: Optional[ElementID] = None,
) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """**Entertain "if M then P" as ink** (M_RESIDENCE §10): inside the agreed
    context (a cell's area, even depth) build the episode exhibit

        ~[  M′  ~[ P ]  ~[ ]  ]

    by three licensed moves — **DC+** (the arena, odd, + the empty inner cut),
    **iteration** of the host cell's content into the arena (inward — the
    premise is M's own ink, identity-preserved), **INS** of ``~[ P ]`` into the
    negative arena. Identity-preserved means each copied line is joined back
    to M's own, and since 2026-11-26 that join is recorded: Dau's IT+ copies
    every vertex (Def 15.2, p.164), so each element goes in by
    ``derived_rules.iterate_and_join`` — the second iteration clause, IT+ with
    the link, two merges — and an element with no line of its own by one IT+. The empty inner cut is the **vacuity rider**: it keeps the pending
    exhibit vacuously true, so the contingent conditional is *entertained*,
    drawn and contestable, while the standing structure asserts nothing.

    Returns the new graph and the executed derivation: ``"DC+"``, then each
    element's iteration steps (``"IT+"`` alone, or ``"ITERATE_VERTEX"``,
    ``"IT+"``, ``"MERGE_VERTICES"`` ×2 per line joined), then ``"INS"``. ``cell`` picks the host (default: the first
    cell); under per-admission cells the iterated premise is the *host cell's*
    content — the episode names which agreed batch it draws on."""
    scroll = find_world_scroll(egi)
    if scroll is None:
        raise ValueError("no standing world-scroll — M is not resident")
    if not scroll.cell_ids:
        raise ValueError("the residence has no cells — nothing to entertain against")
    host = cell if cell is not None else sorted(scroll.cell_ids)[0]
    if host not in scroll.cell_ids:
        raise ValueError(f"{host!r} is not a cell of the residence")

    from derived_rules import iterate_and_join

    g, outer, _inner = _fresh_double_cut(egi, host)
    derivation = ["DC+"]
    # Iterate the host cell's top-level edges and cuts into the arena (vertices
    # ride with their edges — lines of identity extend inward; an isolated
    # vertex is iterated explicitly).
    vertex_ids = {v.id for v in g.V}
    used = {v for inc in g.nu.values() for v in inc}
    for eid in sorted(set(g.get_area(host)) - {outer}):
        if eid in vertex_ids and eid in used:
            continue
        g, steps = iterate_and_join(g, [eid], outer)
        derivation += steps
    g = apply_rule("INS", g, egif=f"~[ {proposal_egif.strip()} ]", target=outer)
    derivation.append("INS")
    assert find_world_scroll(g) is not None
    return g, derivation


def discharge_episode(
    egi: RelationalGraphWithCuts, proposal_egif: str, *,
    cell: Optional[ElementID] = None,
) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """**Discharge a confirmed episode** — drawn modus ponens (M_RESIDENCE §10;
    FIDELITY §3b corollary 3: a fact reaches an even area *derived, never
    inserted*): **IT−** the iterated M′ copies (the warrant emptied against the
    original one level up), **IT−** the vacuity rider (licensed against the
    residence's standing hold — an identical empty cut in an enclosing area),
    **DC−** the now-clean double cut — P's ink lands at the level of the
    original M, in the agreed context.

    LICENSE IS NOT CERTIFICATION (the ⊥-door, §10): the standing hold is ⊥
    among W's conjuncts, so this sequence is licensed whether or not the
    episode was confirmed — under ruling (b) the calculus stays pure and the
    *earning* rides on the record: ``m_steps.discharge_step`` refuses to record
    a discharge without a confirming PEEL to cite, and the polarity gate
    re-asserts the citation. Returns ``(graph, executed derivation)``."""
    scroll = find_world_scroll(egi)
    if scroll is None:
        raise ValueError("no standing world-scroll — M is not resident")
    host, outer, rider, copies = _find_exhibit(egi, scroll, proposal_egif)
    if cell is not None and host != cell:
        raise ValueError(f"the exhibit for {proposal_egif!r} stands in {host!r}, "
                         f"not {cell!r}")
    g = egi
    derivation: List[str] = []
    # Each M′ copy was iterated in and joined back to its original's lines
    # (``entertain_episode``), so it stands on those lines: not what one
    # iteration inserts, and since R13 (2026-11-28) not one deiteration. The
    # derived rule splits the line off, deiterates and merges back; a copy
    # with no line to share is one IT- as before.
    from derived_rules import deiterate_joined
    for eid in sorted(copies, reverse=True):
        g, steps = deiterate_joined(g, [eid])
        derivation += steps
    g = apply_rule("IT-", g, selection=[rider])
    derivation.append("IT-")
    g = apply_rule("DC-", g, selection=[outer])
    derivation.append("DC-")
    # P was scribed as fresh ink by INS, so it arrives carrying its own line
    # for every individual it names. Landing in the cell beside M's standing
    # ink, that leaves two lines of identity for one constant — which says
    # exactly what one line says, and which no linear form can write down. So
    # the lines are joined, and since 2026-11-26 the join is part of the
    # derivation: Dau's own rules, each certified, each recorded
    # (``derived_rules.join_constant_lines``). Before that this called
    # ``vertex_scope.normalize_constants``, which reached the same graph by no
    # rule at all, inside an act recorded as an inference.
    from derived_rules import join_constant_lines
    for label, members in sorted(_touchable_constants(g).items()):
        if len(members) > 1:
            g, steps, _ = join_constant_lines(g, members)
            derivation += steps
    assert find_world_scroll(g) is not None
    return g, derivation


def abandon_episode(
    egi: RelationalGraphWithCuts, proposal_egif: str, *,
    cell: Optional[ElementID] = None,
) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """**Abandon a refuted (or withdrawn) episode**: ERA the whole exhibit cut —
    it stands in a cell's area (even, positive), so erasure is one licensed
    move. The DAG keeps the entertained state; ERA never denies the utterance."""
    scroll = find_world_scroll(egi)
    if scroll is None:
        raise ValueError("no standing world-scroll — M is not resident")
    host, outer, _rider, _copies = _find_exhibit(egi, scroll, proposal_egif)
    if cell is not None and host != cell:
        raise ValueError(f"the exhibit for {proposal_egif!r} stands in {host!r}, "
                         f"not {cell!r}")
    g = apply_rule("ERA", egi, selection=[outer])
    assert find_world_scroll(g) is not None
    return g, ["ERA"]


def withdraw_and_resupply(
    egi: RelationalGraphWithCuts, new_m_egif: str
) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """**Full replacement = world-withdrawal** — the rare case under cells
    (piecemeal retraction is :func:`retract_from_m`; this remains for replacing
    the whole residence, including its husks, which are cuts at odd depth and
    not ERA-licensed):

        ERA [W]   — the residence sits in the positive sheet area: legal, sound, free
        DC+       — open a fresh residence (asserts nothing)
        INS       — posit the amended M as one closed cell

    Executed with real rule applications; returns the new graph and the
    derivation ``["ERA", "DC+", "INS"]``. The withdrawn world is not destroyed:
    the caller's chain keeps the prior state — the DAG remembers."""
    scroll = find_world_scroll(egi)
    if scroll is None:
        raise ValueError("no standing world-scroll to withdraw")
    g = apply_rule("ERA", egi, selection=[scroll.cut_id])
    g, arena = open_arena(g)
    new_m_egif = new_m_egif.strip()
    if new_m_egif:
        g = posit(g, arena, f"~[ {new_m_egif} ]")
    return g, ["ERA", "DC+", "INS"]


__all__ = [
    "WorldScroll", "find_world_scroll", "is_ligature_closed",
    "m_area", "m_element_ids", "m_view",
    "wrap_m", "wrap_state", "enlarge_m", "enlarge_m_recorded", "retract_from_m",
    "entertain_episode", "discharge_episode", "abandon_episode",
    "withdraw_and_resupply",
]
