"""
Derived inference rules — the R7 layer: named moves built *atop* Dau's
primitives, each expanding to a sequence of sound, syntactically-equivalent
rules.  (See ``docs/archived/ORGANON_IMPORT_WALKTHROUGH.md`` §6 — the derived-rule layer
is the prerequisite for scaling EG proofs past toy theorems.)

Both moves here are realizations of the *same* underlying idea — Sowa's
"**insert a connection** between two nodes has the effect of identifying two
nodes" (`cg_hbook.pdf` Fig. 14) = a coreference/identity link = (Arisbe) a shared
line of identity, formalized by Dau, *Mathematical Logic with Diagrams* §16.1
*Derived Rules for Ligatures* (Lemma 16.2 extending a ligature; Definition 16.6 /
Lemma 16.7 merging two vertices under ``ctx(v₁) ≥ ctx(e) = ctx(v₂)``; soundness in
§17).  They differ only in whether the universal is **reused** or **consumed**:

**`universal_instantiation`** — the *reuse* variant (iterate-and-join).
Instantiate a universally-quantified line to a *deeper* existing line while
leaving the universal asserted: IT+ (copy the universal into the deeper target,
producing a fresh line ``z``) → insert ``=``(target, z) in ``z``'s context → merge
``z`` into the target.  This is the move Barbara's step 1 needs and the one a naive
IT+ "quietly drops" (it copies the line as fresh instead of joining it).  The
join is performed here as a **merge**, which rewrites incidence directly.  (An
earlier note here said ``replace_vertex_on_hook`` "rightly refuses a deep hook →
shallow line — that *is* Dau's constraint".  It was not Dau's constraint but an
inverted dominating-nodes test, since corrected: Def 12.9, p.126, *licenses*
replacing a hook by a vertex whose context encloses the edge's.  The merge stays
the move this rule makes.)

**`instantiate_to_lines`** — the *consuming, multi-line* variant (in-place).
Instantiate the universal's own lines to *shallower* existing individuals (e.g.
sheet-level constants), spending the quantifier and leaving the instance in
place: for each ``(source, target)`` insert ``=``(target, source) in the
universal's own (negative) area — a sound insertion — then merge ``source`` into
the (enclosing) ``target``.  ``joins`` may carry several pairs at once, so a
functionality axiom's four lines instantiate to two constants in a single move
(uniqueness-of-group-identity, ``docs/archived/ORGANON_IMPORT_WALKTHROUGH.md`` §4.3).  The
caller discharges the result (a double cut for a single-line universal, the
instantiated scroll for an implication) with the primitive rules.

**`iterate_and_join`** — the fused move the engine's IT+ performed until
2026-11-26, now a recorded sequence of Dau's rules (R8; R11): iteration copies
every vertex of the subgraph (Def 15.2, p.164), and a copy is joined back to
its original by iteration's own identity links and Def 16.6's merge — after
the second iteration clause (p.162) has carried the line into the cut, where
the target is deeper.

**`deiterate_joined`** — its inverse (the author's ruling R13, 2026-11-28): a
copy standing on the very line of its original is not what one iteration
inserts, so it is not one deiteration. The line is split off the copy (Def
16.6), the copy deiterated together with the identity edge that then joins it
(Def 15.2, p.164), and — where the copy stood deeper than its original — the
vertex the split left behind is merged back.

**`join_constant_lines`** — several vertices carrying one constant become one
line, as a recorded sequence of Dau's own rules (Def 24.10, p.269, and Def
16.6, p.174): the Existence of Constants rule where no vertex yet stands at
their least common area, then the Constant Identity Rule and a merge per
vertex.  Every step goes through the door and is certified.

Composes existing public operations only; touches no protected module.
"""

from dataclasses import replace
from typing import Callable, Iterable, List, Optional, Sequence, Tuple

import eg_navigation as nav
from egi_core_dau import AreaPolarity, ElementID, RelationalGraphWithCuts
from calculus_certify import Act, certify, engine_apply, split_unchecked
from proof_authoring import apply_rule
from vertex_splitting_merging_rules import VertexSplitSpec


def universal_instantiation(
    egi: RelationalGraphWithCuts,
    *,
    universal_cut: ElementID,
    target_area: ElementID,
    join_vertex: ElementID,
) -> RelationalGraphWithCuts:
    """Instantiate a single-line universal to an existing line — Dau's
    iterate-and-join (see module docstring).

    Args:
        universal_cut: the cut subgraph of the universal to iterate (it defines
            its own single line of identity, e.g. A1 = ``~[ (M *x) ~[ (P x) ] ]``).
        target_area: the (more deeply nested) area to iterate the copy into.
        join_vertex: the existing line of identity running through
            ``target_area`` that the copy's line is identified with (it survives
            as the single line; the copy's fresh line is merged into it).

    Returns the EGI after the join.  Raises ``ValueError`` if the universal is
    not single-line (multi-line instantiation — e.g. a functionality axiom —
    is a later extension), and ``EngineRefusal`` (an ``AssertionError``) when
    the copy's own area is positive: the join is an edge inserted there (Def
    15.2, p.163), so a universal is not instantiated into a negative area.
    """
    before = {v.id for v in egi.V}
    # A line standing beside the universal that its ink reaches (a constant on
    # the sheet, say) stays one line: copied by iteration, then joined back.
    g, _ = iterate_and_join(egi, [universal_cut], target_area)
    fresh = [vid for vid in ({v.id for v in g.V} - before)]
    if len(fresh) != 1:
        raise ValueError(
            "universal_instantiation expects a single-line universal; "
            f"the iteration introduced {len(fresh)} new lines"
        )
    z = fresh[0]
    return _join_by_inserted_identity(g, survivor=join_vertex, merged=z)


def _join_by_inserted_identity(
    g: RelationalGraphWithCuts, *, survivor: ElementID, merged: ElementID,
) -> RelationalGraphWithCuts:
    """Join ``merged`` to ``survivor`` by two of Dau's rules, each through the
    door: an identity edge inserted in ``merged``'s context (Def 15.2, p.163 —
    an insertion, so that context must be negative, and ``survivor`` must
    dominate it, Def 12.5), then Def 16.6's merge of ``merged`` into
    ``survivor`` along that edge (p.174)."""
    edges = set(g.nu)
    g, _ = certify(g, Act("engine", "INS_EDGE", (survivor, merged), nav.area_of(g, merged), "="))
    (link,) = set(g.nu) - edges
    g, _ = certify(g, Act("merge-checked", "MERGE_VERTICES", (survivor, merged, link)))
    return g


def instantiate_to_lines(
    egi: RelationalGraphWithCuts,
    *,
    universal_cut: ElementID,
    joins: Iterable[Tuple[ElementID, ElementID]],
) -> RelationalGraphWithCuts:
    """Instantiate a universal's own lines *in place* to existing (enclosing)
    lines — the consuming, multi-line variant of the derived UI/join move (see
    module docstring).

    For each ``(source, target)`` in ``joins``: insert an identity edge
    ``=``(target, source) into the universal's negative area (sound — insertion
    in a negative context is always permitted) and merge ``source`` into
    ``target`` (Def 16.6 — the target encloses the source, so
    ``ctx(target) ≥ ctx(edge) = ctx(source)`` holds).  The universal's quantifier
    is thereby spent and the instance is left in place; the caller discharges the
    remaining structure with the primitive rules.

    Args:
        universal_cut: the universal's outer cut.  Its directly-declared lines are
            the instantiation variables, and the identity edges are inserted into
            its area.  Must be a negative (verso/odd) area.
        joins: pairs ``(source_line, target_line)`` — each ``source_line`` declared
            in ``universal_cut`` is identified with the enclosing ``target_line``.
            Several pairs instantiate several lines at once (e.g. four lines of a
            functionality axiom to two constants).

    Returns the EGI after all joins.  Raises ``ValueError`` if the insertion area
    is not negative (an in-place insertion there would be unsound).
    """
    polarity, _ = nav.polarity_of(egi, universal_cut)
    if polarity is not AreaPolarity.NEGATIVE:
        raise ValueError(
            "instantiate_to_lines requires the universal's area to be negative "
            "(verso/odd); an identity-edge insertion in a positive area is unsound"
        )
    g = egi
    for source, target in joins:
        g = _join_by_inserted_identity(g, survivor=target, merged=source)
    return g


def existential_generalization(
    egi: RelationalGraphWithCuts,
    *,
    edge_id: ElementID,
    position: int,
    new_vertex_id: str = "v_eg",
) -> RelationalGraphWithCuts:
    """Detach the hook at ``position`` of ``edge_id`` from its current line onto a
    fresh existential line — the sound *generalization* (weakening) move, the
    inverse twin of the join in :func:`universal_instantiation`.

    ``(P … a …) ⊢ (P … *z …)``: a relation argument tied to a named/shared line
    ``a`` is loosened to "some line."  Realized as **Dau's vertex split**
    (Def. 16.6 / Lemma 16.7 — split ``a`` into ``a, a'`` joined by ``=``, moving
    this one hook to ``a'``; split/merge are syntactically equivalent) **followed
    by erasing the resulting identity edge** in its (positive) context (the basic
    erasure rule — erasing in an even area is sound and is exactly the weakening
    that turns ``a = a'`` into "``a'`` is some line").

    Precedents: Sowa's **detach** generalization rule (the inverse of join,
    ``u ⊃ v``; CG handbook Fig. 11/14); Peirce's permission to erase an
    evenly-enclosed branch of a line of identity (``Signs of Logic``; CP 4.505 —
    "a line of identity whose outermost part is evenly enclosed refers to
    *something*").  The split half is ``VertexSplittingRule`` (Lemma 16.7); the
    erase half is the ``ERA`` primitive.

    Args:
        edge_id: the relation edge one of whose hooks is being loosened.
        position: the hook index in ``ν(edge_id)`` to detach (0-based).
        new_vertex_id: id for the fresh existential line (must be unique).

    Returns the EGI with that hook on a fresh existential line.  Raises (via the
    ``ERA`` engine) if the identity edge's context is not positive — generalization
    is only sound in an even area.
    """
    v = egi.nu[edge_id][position]
    target_context = nav.area_of(egi, edge_id)

    spec = VertexSplitSpec(
        source_vertex=v,
        target_context=target_context,
        hooks_to_move=[(edge_id, position)],
        new_vertex_id=new_vertex_id,
    )
    g, _ = split_unchecked(egi, spec)
    # _apply_vertex_split rebuilds without rho/variable_names/alphabet — restore
    # them (the split touches neither; the new line is simply absent from both).
    g = replace(
        g, rho=egi.rho, variable_names=egi.variable_names, alphabet=egi.alphabet
    )

    # Erase the freed identity edge =(v, v') in its positive context: this is the
    # weakening (a = a' ↦ a' existential).
    identity_edge_id = f"id_{v}_{new_vertex_id}"
    g = apply_rule("ERA", g, selection=[identity_edge_id])
    # ERA takes the edge only (Def 15.2, p.163). Where the detached hook was the
    # old line's last, that line now stands isolated and is erased by its own
    # rule — until 2026-11-26 the erasure above took it along.
    return erase_if_isolated(g, v, target_context)[0]


# What erases a vertex that an edge's erasure has left isolated: Def 15.2
# (p.164) for a line, Def 24.10 (p.269) for a name.
VERTEX_ERASURE_RULES = frozenset({"VERTEX_ERA", "CONSTANT_EXISTENCE"})


def erase_if_isolated(
    egi: RelationalGraphWithCuts, vertex_id: ElementID, area: ElementID
) -> Tuple[RelationalGraphWithCuts, Optional[str]]:
    """Erase ``vertex_id`` if it stands in ``area`` and no edge reaches it.

    The step that follows an edge's erasure when the caller means the line to
    go with its last edge. A generic vertex goes by the vertex rule (Def 15.2,
    p.163: "an isolated vertex may be erased from arbitrary contexts"), a
    constant by Existence of Constants (Def 24.10, p.269); both are
    equivalences, and the step is certified through the door.

    A vertex some edge still reaches is left alone, and so is one standing
    outside ``area`` — in an enclosing context it is another reader's line.
    Returns the graph and the rule applied, or ``None`` when nothing was."""
    if egi.get_context(vertex_id) != area or any(vertex_id in inc for inc in egi.nu.values()):
        return egi, None
    rule = "VERTEX_ERA" if egi.get_vertex(vertex_id).is_generic else "CONSTANT_EXISTENCE"
    g, _ = certify(egi, Act("engine", rule, (vertex_id,)))
    return g, rule


def universal_generalization(
    egi: RelationalGraphWithCuts,
    *,
    derive_body: Callable[
        [RelationalGraphWithCuts, ElementID, ElementID], RelationalGraphWithCuts
    ],
    axioms: Iterable = (),
) -> RelationalGraphWithCuts:
    """Close a universal ``∀x G(x)`` via the Dau-native **scaffold tactic** —
    NOT a final-graph rewrite ``∃ ⤳ ∀`` (which is provably unsound; see
    ``docs/UNIVERSAL_GENERALIZATION_DAU_HOMEWORK.md``).  The tactic realizes the
    UG metatheorem (``Γ ⊢ φ(x)``, ``x`` not free in ``Γ`` ⟹ ``Γ ⊢ ∀x φ(x)``)
    as a construction in which ``x`` is **universal from the start** and the
    body is re-derived beneath it:

    1. ``DC+`` an empty double cut on the sheet — the universal scaffold
       ``~[ ~[ ] ]`` (double-cut rule, an equivalence in any context).
    2. Insert an isolated generic vertex ``[*x]`` on the *outer* (negative)
       cut — Dau's isolated-vertex rule (Def. 24.10), an **equivalence valid in
       arbitrary contexts**; this step asks for a negative one.  ``x`` is
       now oddly enclosed = universal, bound to nothing (``∀x⊤ ∧ A ≡ A``).
    3. ``IT+`` each of ``axioms`` (sheet subgraphs that do **not** mention
       ``x``) into the *inner* (positive, depth-2) cut — iteration, an
       equivalence.
    4. Hand the inner area to ``derive_body(egi, inner_area, x_vertex)``, which
       must re-derive the body ``G(x)`` there **composing sound public ops
       only** (every polarity-sensitive move that ran on the sheet, depth 0
       positive, is equally legal at depth 2 positive) and erase the spent
       axiom copies, leaving the inner cut holding exactly ``G(x)``.

    Result: ``A ~[ [*x] ~[ G(x) ] ]`` = ``A ∧ ∀x G(x)`` — sound *by
    construction*: every step is a Dau primitive or a composition of them; the
    one load-bearing primitive (isolated-vertex insertion as an equivalence in
    any context) is Dau Def. 24.10.

    Args:
        derive_body: callable ``(egi, inner_area_id, x_vertex_id) -> egi``
            that derives ``G(x)`` inside the inner area via public ops.
        axioms: sheet subgraphs to iterate into the inner area before the body
            derivation runs — each an element id, a list of ids, or a locator
            ``callable(egi) -> id|list`` resolved against the current state.

    Returns the EGI with the closed universal on the sheet.
    """

    # 1 — DC+ an empty double cut on the sheet (equivalence, any context).
    cuts_before = {c.id for c in egi.Cut}
    g = apply_rule("DC+", egi, selection=[], target=egi.sheet)
    new_cuts = {c.id for c in g.Cut} - cuts_before
    outer = next(c for c in new_cuts if nav.area_of(g, c) == g.sheet)
    inner = next(c for c in new_cuts if c != outer)

    # 2 — insert the isolated generic vertex [*x] on the negative outer cut
    # (Dau Def. 24.10 — an equivalence, in arbitrary contexts).
    verts_before = {v.id for v in g.V}
    result, _ = engine_apply("HEAVY_DOT", g, outer, frozenset())
    if not result.success:
        raise ValueError(f"isolated-vertex insertion failed: {result.error_message}")
    # The engine rebuilds without rho/variable_names/alphabet — restore them
    # (the insertion touches none; the new line is simply absent from each).
    g = replace(
        result.result_egi,
        rho=g.rho, variable_names=g.variable_names, alphabet=g.alphabet,
    )
    x = next(iter({v.id for v in g.V} - verts_before))

    # 3 — iterate the axioms into the positive inner cut (equivalence).
    for spec in axioms:
        sel = spec(g) if callable(spec) else spec
        if isinstance(sel, str):
            sel = [sel]
        g, _ = iterate_and_join(g, sel, inner)

    # 4 — re-derive the body G(x) in the inner (positive) area.
    return derive_body(g, inner, x)


__all__ = [
    "iterate_and_join",
    "deiterate_joined",
    "universal_instantiation",
    "instantiate_to_lines",
    "existential_generalization",
    "universal_generalization",
]


# The rules ``iterate_and_join`` applies, for a record that must say what a
# derivation may hold in place of the single "IT+" it used to.
ITERATE_AND_JOIN_RULES = frozenset({"SPLIT_VERTEX", "ITERATE_VERTEX", "IT+", "ORIENT_IDENTITY",
                                    "MERGE_VERTICES"})


def iterate_and_join(
    egi: RelationalGraphWithCuts,
    selection: Sequence[ElementID],
    target: ElementID,
    *,
    joins: Optional[Iterable[ElementID]] = None,
) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """Iterate ``selection`` into ``target`` and join each copied line back to
    its original — ITERATE_AND_JOIN, a derived rule (the author's rulings R8
    and R11; calculus-conformance specification §4.1, §7a).

    Dau's iteration copies every vertex of the subgraph (Def 15.2, p.164), so
    the copy of ``(P x)`` is ``(P x′)`` on a line of its own. This rule makes
    it ``(P x)`` again, by rules that each say what they do. For each vertex v
    of the subgraph standing in the selection's own area (``joins`` narrows
    which; default all of them):

    * target deeper than that area —
      1. **ITERATE_VERTEX** (the second iteration clause, p.162): a new vertex
         w in the target, joined to v;
      2. **IT+** with the copy v′ linked to w, which is in the target and
         Θ-related to v (p.164: the sets W_v);
      3. **MERGE_VERTICES** (Def 16.6, p.174): w into v′;
      4. **MERGE_VERTICES**: v′ into v, along the edge step 1 scribed.
    * target the same area — **IT+** with v′ linked to v itself (Θ is
      reflexive); **ORIENT_IDENTITY** (Def 12.14, p.137), because that link
      runs from the copy, ν = (v′, v) (p.164), and a merge erases the vertex
      at its edge's second end (Def 16.6, p.174; the author's ruling R27,
      2026-11-30); then one **MERGE_VERTICES**, v′ into v.

    The deeper case needs no turn: the link (v′, w) ends on w, which goes
    first, and step 1's edge (v, w) then ends on v′.

    The two merges run in the order that works for a constant too: w, which
    is generic, is merged into the copy, and the copy into its namesake, so no
    name is ever erased (Def 24.10, p.268). The order reproduced by hand in
    ``tests/test_conformance_expansions.py`` — v′ into w, then w into v —
    reaches the same graph for a generic line.

    **A line from outside (R21, 2026-11-29).** An edge of the subgraph hooked
    to a vertex v standing in a context that ENCLOSES the selection's is in no
    subgraph as it stands (Def 12.10, p.132), and IT+ refuses it. Dau's road
    (§25.2, p.288) is taken for each such v, whatever ``joins`` says: first
    **SPLIT_VERTEX** — "adding a vertex to a ligature" (Def 12.14, p.137),
    which is Def 16.6's split with those hooks moved (p.173, 175) — puts a
    vertex v′ in the selection's area, joined to v, and the edge on it; v′ is
    then a line of the subgraph's own area and is iterated and joined as
    above; and a last **MERGE_VERTICES** takes v′ back into v.

    With no vertex to join and no line from outside this is one IT+ and
    nothing else. Every step goes through the door and is certified. Returns
    the graph and the rules applied in order."""
    selection = list(dict.fromkeys(selection))
    if not selection:
        raise ValueError("iterate_and_join needs a selection")
    areas = {egi.get_context(x) for x in selection}
    if len(areas) != 1:
        raise ValueError("iterate_and_join takes a selection standing in one area")
    (source,) = areas
    vertex_ids = {v.id for v in egi.V}
    inside, stack = set(selection), list(selection)
    while stack:
        for nested in egi.area.get(stack.pop(), ()):
            if nested not in inside:
                inside.add(nested)
                stack.append(nested)
    top = sorted(
        {x for x in selection if x in vertex_ids}
        | {v for e in inside if e in egi.nu for v in egi.nu[e]
           if egi.get_context(v) == source})
    if joins is None:
        joined = top
    else:
        joined = sorted(set(joins))
        if not set(joined) <= set(top):
            raise ValueError(
                "iterate_and_join can join only a vertex of the iterated subgraph "
                "standing in the selection's own area")

    g, derivation = egi, []

    # R21 (2026-11-29). An edge of the subgraph hooked to a vertex that stands
    # in a context ENCLOSING the selection's is in no subgraph as it stands
    # (Def 12.10, p.132: an edge's vertices are the subgraph's, each in its
    # context or one of its cuts). Dau's road (§25.2, p.288): add a vertex to
    # the ligature — Def 12.14 (p.137), the split with the hooks moved (Def
    # 16.6, p.173; p.175 for one hook) — so the edge hangs on a vertex of the
    # subgraph's own area; iterate; remove the vertex again.
    outer: dict = {}
    for edge in sorted(e for e in inside if e in egi.nu):
        for position, v in enumerate(egi.nu[edge]):
            if v not in inside and egi.get_context(v) != source:
                outer.setdefault(v, []).append((edge, position))
    added = []
    taken = set(vertex_ids)
    for v in sorted(outer):
        new = next(f"{v}_ol{n}" for n in range(len(taken) + 1) if f"{v}_ol{n}" not in taken)
        taken.add(new)
        edges = set(g.nu)
        g, _ = split_unchecked(g, VertexSplitSpec(
            source_vertex=v, target_context=source, hooks_to_move=list(outer[v]),
            new_vertex_id=new, named=True))
        (link,) = set(g.nu) - edges
        derivation.append("SPLIT_VERTEX")
        added.append((v, new, link))
    selection = selection + [new for _v, new, _link in added]
    joined = joined + [new for _v, new, _link in added]

    anchor, extension = {}, {}
    for v in joined:
        if target == source:
            anchor[v] = v
            continue
        vertices, edges = {x.id for x in g.V}, set(g.nu)
        g, _ = certify(g, Act("engine", "ITERATE_VERTEX", (v,), target))
        (anchor[v],) = {x.id for x in g.V} - vertices
        (extension[v],) = set(g.nu) - edges
        derivation.append("ITERATE_VERTEX")

    vertices, edges = {x.id for x in g.V}, set(g.nu)
    g, _ = certify(g, Act("engine", "IT+", tuple(selection), target,
                          links=tuple((v, anchor[v]) for v in joined)))
    derivation.append("IT+")
    fresh_edges = set(g.nu) - edges
    link_of = {}
    for v in joined:
        (link_of[v],) = [e for e in fresh_edges if g.rel[e] == "="
                         and g.nu[e][1] == anchor[v] and g.nu[e][0] not in vertices]
    for v in joined:
        link = link_of[v]
        copy = g.nu[link][0]
        if anchor[v] == v:
            # The link runs from the copy; the copy is the vertex that goes.
            g, _ = certify(g, Act("engine", "ORIENT_IDENTITY", (link,)))
            g, _ = certify(g, Act("merge-checked", "MERGE_VERTICES", (v, copy, link)))
            derivation += ["ORIENT_IDENTITY", "MERGE_VERTICES"]
            continue
        g, _ = certify(g, Act("merge-checked", "MERGE_VERTICES", (copy, anchor[v], link)))
        g, _ = certify(g, Act("merge-checked", "MERGE_VERTICES", (v, copy, extension[v])))
        derivation += ["MERGE_VERTICES", "MERGE_VERTICES"]
    # Removing the added vertices: each back into the outer vertex it came off,
    # along the edge its split scribed, taking the copied edge's hook with it.
    for v, new, link in added:
        g, _ = certify(g, Act("merge-checked", "MERGE_VERTICES", (v, new, link)))
        derivation.append("MERGE_VERTICES")
    return g, derivation


# The rules ``deiterate_joined`` applies, for a record that must say what a
# derivation may hold in place of the single "IT-" it used to.
DEITERATE_JOINED_RULES = frozenset({"SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"})


def legacy_expansion(rule_name: str, refusal: str):
    """The derived rule an old single step amounts to, where the engine now
    refuses that step and its refusal names the rule (ruling R5's legacy
    expansion): a function ``(egi, selection, target) -> (graph, derivation)``,
    or ``None`` when the refusal is for anything else.

    * ``IT-`` refused as a copy hooked onto a line it does not hold (R13,
      R21) — :func:`deiterate_joined`.
    * ``IT+`` refused for an edge on a line from outside its area (R21) —
      :func:`iterate_and_join` joining none of the subgraph's own lines: the
      old step copied those and left the copies apart."""
    if rule_name == "IT-" and "DEITERATE_JOINED" in refusal:
        return lambda egi, selection, _target: deiterate_joined(egi, selection)
    if rule_name == "IT+" and "ITERATE_AND_JOIN" in refusal:
        from subgraph_closure_validator import top_elements

        return lambda egi, selection, target: iterate_and_join(
            egi, sorted(top_elements(egi, frozenset(selection))), target, joins=())
    return None


def deiterate_joined(
    egi: RelationalGraphWithCuts,
    candidate: Sequence[ElementID],
) -> Tuple[RelationalGraphWithCuts, List[str]]:
    """Deiterate ``candidate``, a copy that hooks the very line of its
    original — DEITERATE_JOINED, a derived rule (the author's ruling R13;
    calculus-conformance specification §3.3m). The inverse of
    :func:`iterate_and_join`.

    One iteration copies every vertex of the subgraph (Dau Def 15.2, p.164),
    so beside ``*x (P x)`` it inserts ``(P x′)`` on a line of its own, joined
    to x — if at all — by an identity edge the rule adds. A candidate ``(P x)``
    is that copy after a merge. This rule undoes the merge first. For each
    vertex v that stands in the original's own area and that the candidate
    hooks:

    * candidate beside its original —
      1. **SPLIT_VERTEX** (Def 16.6, p.173): v into v and v′, the candidate's
         hooks moved to v′ and the two joined by an identity edge (v, v′);
      2. **ORIENT_IDENTITY** (Def 12.14, p.137): that edge turned to (v′, v);
      3. **IT-**: the candidate, v′ and that edge — what iterating the original
         with v′ linked to v inserts (Θ is reflexive).
    * candidate deeper than its original —
      1. **SPLIT_VERTEX**: v into v and w, w in the candidate's area;
      2. **SPLIT_VERTEX**: w into w and v′, the candidate's hooks on v′;
      3. **ORIENT_IDENTITY**: the edge (w, v′) turned to (v′, w);
      4. **IT-**: the candidate, v′ and the edge to w, which stands in the
         candidate's area and is Θ-related to v (p.164: the sets W_v);
      5. **MERGE_VERTICES** (Def 16.6, p.174): w, now idle, into v.

    The turn is there since 2026-11-29. A split scribes its edge from the old
    vertex to the new, ν′(e′) = (v, v′); the edge an iteration adds runs from
    the copy to the vertex already there, ν′(e_v,w) = ((v, 2), (w, 1)) (Def
    15.2, p.164). Dau's version of 13 September 2006 had the iteration's edge
    the other way, so that the split's edge *was* an iteration's link and no
    turn was needed; the author ruled that the version of 23 January 2008
    governs, and that the link be held to it (R18, R20).

    A named v is split into vertices carrying its name, so the copy of a named
    vertex is a named vertex and no name is erased on the way (Def 24.10,
    p.268). With no such vertex this is one IT- and nothing else.

    **A line from outside (R21, 2026-11-29).** Where candidate and original
    hook the same vertex v standing in a context that ENCLOSES the original's,
    neither is in a subgraph (Def 12.10, p.132). A vertex is added to the
    ligature first (Def 12.14, p.137; §25.2, p.288): one **SPLIT_VERTEX** moves
    the hooks of both onto a vertex v′ in the original's area; v′ is then the
    original's own line and the candidate is taken off it as above; and a
    last **MERGE_VERTICES** takes v′ back into v.

    Every step goes through the door and is certified. Returns the graph and
    the rules applied in order; raises ``EngineRefusal`` where the candidate
    is a copy of nothing."""
    from calculus_certify import EngineRefusal
    from formal_transformation_rules import DeiterationRule
    from subgraph_closure_validator import SubgraphClosureValidator, top_elements

    candidate = list(dict.fromkeys(candidate))
    if not candidate:
        raise ValueError("deiterate_joined needs a candidate")
    tops = top_elements(egi, candidate)
    areas = {egi.get_context(x) for x in tops}
    if len(areas) != 1:
        raise ValueError("deiterate_joined takes a candidate standing in one area")
    (area,) = areas
    whole = frozenset(SubgraphClosureValidator(egi).named_by(candidate))

    rule = DeiterationRule()
    found = rule.find_originals(egi, whole, area, joined=True)
    if not found:
        raise EngineRefusal(rule.why_no_original(egi, whole, area))
    # The nearest original: the candidate's own area is searched first.
    order = rule._get_nesting_hierarchy(egi, area)
    source_area = min((f[0] for f in found), key=order.index)
    mapping = next(f[2] for f in found if f[0] == source_area)

    # The lines the candidate shares with its original: a vertex outside the
    # candidate that one of its edges hooks. ``hooks`` holds those standing in
    # the original's own area (R13); ``outer`` those standing in a context
    # that encloses it (R21, 2026-11-29).
    hooks, outer = {}, {}
    for edge in sorted(e for e in whole if e in egi.nu):
        for position, v in enumerate(egi.nu[edge]):
            if v in whole:
                continue
            shared = hooks if egi.get_context(v) == source_area else outer
            shared.setdefault(v, []).append((edge, position))
    if not hooks and not outer:
        g, _ = certify(egi, Act("engine", "IT-", tuple(tops), area))
        return g, ["IT-"]

    g, derivation = egi, []
    taken = {v.id for v in egi.V}

    # R21. An edge hooked to a vertex of an enclosing context is in no
    # subgraph as it stands (Def 12.10, p.132), the original's no more than
    # the candidate's. Dau's road (§25.2, p.288, step 5): add a vertex to the
    # ligature first — Def 12.14 (p.137), the split with the hooks moved (Def
    # 16.6, p.173) — so that original and candidate hang on a vertex of the
    # original's own area. From there it is the deiteration of a copy joined
    # to its original's own line, below; and the added vertex is removed last.
    added = []
    for v in sorted(outer):
        new = next(f"{v}_ol{n}" for n in range(len(taken) + 1) if f"{v}_ol{n}" not in taken)
        taken.add(new)
        moved = outer[v] + [(mapping.edge_mapping[edge], position) for edge, position in outer[v]]
        edges = set(g.nu)
        g, _ = split_unchecked(g, VertexSplitSpec(
            source_vertex=v, target_context=source_area, hooks_to_move=moved,
            new_vertex_id=new, named=True))
        (link,) = set(g.nu) - edges
        derivation.append("SPLIT_VERTEX")
        added.append((v, new, link))
        hooks[new] = outer[v]

    def split(g, vertex, moved):
        new = next(f"{vertex}_dj{n}" for n in range(len(taken) + 1)
                   if f"{vertex}_dj{n}" not in taken)
        taken.add(new)
        edges = set(g.nu)
        g, _ = split_unchecked(g, VertexSplitSpec(
            source_vertex=vertex, target_context=area, hooks_to_move=list(moved),
            new_vertex_id=new, named=True))
        (link,) = set(g.nu) - edges
        derivation.append("SPLIT_VERTEX")
        return g, new, link

    copies, links, idle = [], [], []
    for v in sorted(hooks):
        if area == source_area:
            g, copy, link = split(g, v, hooks[v])
        else:
            g, carried, outer_link = split(g, v, hooks[v])
            g, copy, link = split(g, carried, hooks[v])
            idle.append((v, carried, outer_link))
        copies.append(copy)
        links.append(link)

    # Def 16.6 scribes the split's edge from the old vertex to the new,
    # ν′(e′) = (v, v′); the edge an iteration adds runs from the copy to the
    # vertex already there (Def 15.2, p.164). So each is turned (Def 12.14,
    # p.137) before the copy is read as what one iteration inserts.
    for link in links:
        g, _ = certify(g, Act("engine", "ORIENT_IDENTITY", (link,)))
        derivation.append("ORIENT_IDENTITY")

    g, _ = certify(g, Act("engine", "IT-", tuple(tops) + tuple(copies) + tuple(links), area))
    derivation.append("IT-")
    for v, carried, outer_link in idle:
        g, _ = certify(g, Act("merge-checked", "MERGE_VERTICES", (v, carried, outer_link)))
        derivation.append("MERGE_VERTICES")
    for v, new, link in added:
        g, _ = certify(g, Act("merge-checked", "MERGE_VERTICES", (v, new, link)))
        derivation.append("MERGE_VERTICES")
    return g, derivation


# The rules ``join_constant_lines`` applies, for a record that must say what a
# derivation's tail may hold.
CONSTANT_JOIN_RULES = frozenset({"CONSTANT_EXISTENCE", "CONSTANT_IDENTITY", "MERGE_VERTICES"})


def join_constant_lines(
    egi: RelationalGraphWithCuts,
    members: Sequence[ElementID],
    *,
    prefer: Optional[ElementID] = None,
) -> Tuple[RelationalGraphWithCuts, List[str], ElementID]:
    """Make one line of identity of ``members``, vertices carrying one constant.

    A constant mentioned in several spots is one individual, so the lines may
    be joined — and the join is a derivation, not a rewrite. The expansion
    (calculus-conformance specification §4.4; reproduced by hand in
    ``tests/test_conformance_expansions.py`` before it was built):

    1. the *hub* is a member standing at the least common area of all the
       members' contexts — ``prefer`` if it stands there, else the first by
       canonical signature and then id. Where no member stands there (two
       mentions in sibling cuts), **CONSTANT_EXISTENCE** adds a fresh vertex of
       that name at that area (Def 24.10, p.269: "In each context c, we may
       add a fresh vertex v with ρ(v) = C");
    2. each other member w is linked to the hub by **CONSTANT_IDENTITY**, the
       link scribed in ctx(w), which both vertices enclose (p.269:
       c ≤ ctx(v) and c ≤ ctx(w));
    3. w is merged into the hub by **MERGE_VERTICES** (Def 16.6, p.174:
       ctx(v₁) ≥ ctx(e) = ctx(v₂)), the hub inheriting w's hooks — all inside
       ctx(w), which the hub encloses.

    Nothing moves inward, and every graph on the way is an EGI. Returns the
    graph, the rules applied in order, and the surviving vertex's id."""
    from vertex_scope import _least_common_area

    members = list(dict.fromkeys(members))
    by_id = {v.id: v for v in egi.V}
    labels = {by_id[m].label for m in members if m in by_id and not by_id[m].is_generic}
    if len(members) < 2 or len(labels) != 1 or any(
            m not in by_id or by_id[m].is_generic for m in members):
        raise ValueError("join_constant_lines takes two or more vertices carrying one constant")
    (label,) = labels

    target = _least_common_area(egi, {egi.get_context(m) for m in members})
    standing = [m for m in members if egi.get_context(m) == target]
    derivation: List[str] = []
    if prefer in standing:
        hub = prefer
    elif len(standing) == 1:
        hub = standing[0]
    elif standing:
        from canonical_signature import compute_canonical_signatures
        signatures, _, _ = compute_canonical_signatures(egi)
        hub = min(standing, key=lambda m: (repr(signatures.get(m)), m))
    else:
        before = set(by_id)
        egi, _ = certify(egi, Act("engine", "CONSTANT_EXISTENCE", (), target, label))
        (hub,) = {v.id for v in egi.V} - before
        derivation.append("CONSTANT_EXISTENCE")

    for w in sorted(m for m in members if m != hub):
        links = set(egi.nu)
        egi, _ = certify(egi, Act("engine", "CONSTANT_IDENTITY", (hub, w), egi.get_context(w)))
        (link,) = set(egi.nu) - links
        egi, _ = certify(egi, Act("merge-checked", "MERGE_VERTICES", (hub, w, link)))
        derivation += ["CONSTANT_IDENTITY", "MERGE_VERTICES"]
    return egi, derivation, hub
