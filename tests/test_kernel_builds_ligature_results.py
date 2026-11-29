"""The six rules of Dau's Chapter 16, each held to a result the kernel builds.

Until 2026-11-29 the kernel built no licensed result for moving a branch,
extending, retracting or rearranging a ligature, or for splitting and merging
a vertex. It accepted on the precondition, EGI-hood, an unchanged multiset of
non-identity relations and the counts of vertices and identity edges — so a
result with the right counts and the wrong hooks was certified. Reading the
engine against Dau's text for this change found one: on
``*x *y *u (= x y) ~[ (= x u) ]`` the engine's rearrangement of {x, y} scribed
an identity between ``u`` and the ligature on the sheet, where it had stood
only under the cut, and the kernel accepted the step.

Every graph a case expects is built here by hand, from the data model's own
constructors, and never by the kernel's: the kernel is what is being held.

Dau, *Mathematical Logic with Diagrams*: Lemma 16.1 (p.169), Lemma 16.2
(p.172), Lemma 16.3 (p.173), Def 16.4 and Cor 16.5 (p.174-175), Def 16.6
(p.175-176); §24.4 (p.275) carries them over to graphs with constants "as long
as we do not change the set of its labels".
"""
from frozendict import frozendict

import dau_kernel
import tarski
from calculus_certify import Act, certify
from dau_kernel import ACCEPTED, REJECTED, Move, check_step, same_graph
from egi_core_dau import Edge, RelationalGraphWithCuts, Vertex
from egif_parser_dau import parse_egif


# -- building by hand ----------------------------------------------------------

def _edit(g, *, drop=(), vertices=(), edges=(), hooks=None):
    """``g`` with elements dropped, vertices ``(id, constant or None, area)``
    and edges ``(id, relation, (vertex, …), area)`` added, and hooks
    ``{(edge, position): vertex}`` moved. Nothing here calls the kernel."""
    drop = set(drop)
    V = [v for v in g.V if v.id not in drop]
    V += [Vertex(i) if name is None else Vertex(i, label=name, is_generic=False)
          for i, name, _area in vertices]
    E = [e for e in g.E if e.id not in drop] + [Edge(i) for i, _r, _s, _a in edges]
    nu = {e: list(s) for e, s in g.nu.items() if e not in drop}
    for (e, position), vertex in (hooks or {}).items():
        nu[e][position] = vertex
    rel = {e: r for e, r in g.rel.items() if e not in drop}
    area = {k: set(x) - drop for k, x in g.area.items()}
    for i, _name, where in vertices:
        area[where].add(i)
    for i, relation, sequence, where in edges:
        nu[i], rel[i] = list(sequence), relation
        area[where].add(i)
    return RelationalGraphWithCuts(
        V=frozenset(V), E=frozenset(E), nu=frozendict({e: tuple(s) for e, s in nu.items()}),
        sheet=g.sheet, Cut=g.Cut,
        area=frozendict({k: frozenset(x) for k, x in area.items()}), rel=frozendict(rel))


def _edge(g, relation):
    (e,) = [e for e in g.nu if g.rel[e] == relation]
    return e


def _on(g, relation):
    """The vertex the one edge of ``relation`` hooks first."""
    return g.nu[_edge(g, relation)][0]


def _status(g, move, h):
    return check_step(g, move, h).status


def _equivalent(g, h) -> bool:
    relations, constants = tarski.vocabulary(g, h)
    for size in (1, 2, 3):
        structures, _ = tarski.universe(relations, constants, size, cap=4096, sample_n=64, seed=1)
        if tarski.model_set(g, structures) != tarski.model_set(h, structures):
            return False
    return True


def _three():
    """``x = y`` on the sheet, ``P`` on x, ``Q`` on y, and a bystander z."""
    g = parse_egif("*x *y *z (= x y) (P x) (Q y) (R z)")
    return g, _on(g, "P"), _on(g, "Q"), _on(g, "R"), _edge(g, "=")


# -- every judged rule has a result to be held to -------------------------------

def test_no_rule_is_accepted_on_counts():
    """The kernel keeps no postcondition check, and every rule it judges has a
    builder of its licensed results."""
    assert not hasattr(dau_kernel, "POSTCONDITION_RULES")
    assert not hasattr(dau_kernel, "postconditions")
    judged = {rule.name for rule in dau_kernel.RULE_TABLE if rule.judged}
    assert set(dau_kernel.LICENSED) == judged


# -- merging two vertices (Def 16.6, p.176) --------------------------------------

def test_a_merge_puts_the_hooks_of_v2_on_v1():
    g, x, y, _z, e = _three()
    h = _edit(g, drop=(y, e), hooks={(_edge(g, "Q"), 0): x})
    assert _status(g, Move("MERGE_VERTICES", (x, y, e)), h) == ACCEPTED


def test_a_merge_that_puts_a_hook_on_a_third_vertex_is_rejected():
    """One vertex and one identity edge fewer, every relation still there —
    and ``Q`` now said of the bystander."""
    g, x, y, z, e = _three()
    h = _edit(g, drop=(y, e), hooks={(_edge(g, "Q"), 0): z})
    assert _status(g, Move("MERGE_VERTICES", (x, y, e)), h) == REJECTED


# -- splitting a vertex (Def 16.6, p.175) ----------------------------------------

def _split_case():
    g = parse_egif("*x (P x) (Q x)")
    x = _on(g, "P")
    return g, x, Move("SPLIT_VERTEX", (x,), g.sheet, hooks=((_edge(g, "P"), 0),))


def test_a_split_moves_the_named_hooks_to_the_new_vertex():
    g, x, move = _split_case()
    h = _edit(g, vertices=[("n", None, g.sheet)], edges=[("i", "=", (x, "n"), g.sheet)],
              hooks={(_edge(g, "P"), 0): "n"})
    assert _status(g, move, h) == ACCEPTED


def test_a_split_that_moves_another_hook_is_rejected():
    g, x, move = _split_case()
    h = _edit(g, vertices=[("n", None, g.sheet)], edges=[("i", "=", (x, "n"), g.sheet)],
              hooks={(_edge(g, "Q"), 0): "n"})
    assert _status(g, move, h) == REJECTED


def test_a_split_links_the_old_vertex_to_the_new_in_that_order():
    """ν′(e′) = (v, v′), as the definition has it (p.175)."""
    g, x, move = _split_case()
    h = _edit(g, vertices=[("n", None, g.sheet)], edges=[("i", "=", ("n", x), g.sheet)],
              hooks={(_edge(g, "P"), 0): "n"})
    assert _status(g, move, h) == REJECTED


def test_a_split_s_new_vertex_may_carry_the_split_vertex_s_own_name_and_no_other():
    """The author's ruling of 2026-11-28, held now by a built result."""
    g = parse_egif('(P "a") (Q "a")')
    a = _on(g, "P")
    move = Move("SPLIT_VERTEX", (a,), g.sheet, hooks=((_edge(g, "P"), 0),))

    def twin(name):
        return _edit(g, vertices=[("n", name, g.sheet)], edges=[("i", "=", (a, "n"), g.sheet)],
                     hooks={(_edge(g, "P"), 0): "n"})

    assert _status(g, move, twin(None)) == ACCEPTED
    assert _status(g, move, twin("a")) == ACCEPTED
    assert _status(g, move, twin("b")) == REJECTED


# -- moving a branch (Lemma 16.1, p.169) -----------------------------------------

def test_a_branch_moves_from_one_vertex_of_the_pair_to_the_other():
    g = parse_egif("*x *y *z (= x y) (P x) (Q z)")
    x, z, e = _on(g, "P"), _on(g, "Q"), _edge(g, "=")
    (y,) = set(g.nu[e]) - {x}
    move = Move("MOVE_BRANCHES", (x, y), g.sheet)
    assert _status(g, move, _edit(g, hooks={(_edge(g, "P"), 0): y})) == ACCEPTED
    # The same counts, and a hook that was never on either vertex has moved.
    assert _status(g, move, _edit(g, hooks={(_edge(g, "Q"), 0): y})) == REJECTED
    assert z not in (x, y)


def test_one_application_moves_one_hook():
    """"Replacing v_a by v_b on the hook (e, i)" (p.169): one hook."""
    g = parse_egif("*x *y (= x y) (P x) (Q x)")
    x, e = _on(g, "P"), _edge(g, "=")
    (y,) = set(g.nu[e]) - {x}
    both = _edit(g, hooks={(_edge(g, "P"), 0): y, (_edge(g, "Q"), 0): y})
    assert _status(g, Move("MOVE_BRANCHES", (x, y), g.sheet), both) == REJECTED


# -- retracting a ligature (Lemma 16.3, p.173) -----------------------------------

def test_a_retraction_leaves_one_vertex_carrying_every_hook():
    g, x, y, _z, e = _three()
    move = Move("RETRACT_LIGATURE", (x, y), g.sheet)
    to_x = _edit(g, drop=(y, e), hooks={(_edge(g, "Q"), 0): x})
    to_y = _edit(g, drop=(x, e), hooks={(_edge(g, "P"), 0): y})
    assert _status(g, move, to_x) == ACCEPTED
    assert _status(g, move, to_y) == ACCEPTED       # the lemma says only "let w0 ∈ W"


def test_a_retraction_that_puts_a_hook_on_a_bystander_is_rejected():
    g, x, y, z, e = _three()
    h = _edit(g, drop=(y, e), hooks={(_edge(g, "Q"), 0): z})
    assert _status(g, Move("RETRACT_LIGATURE", (x, y), g.sheet), h) == REJECTED


def test_a_retraction_keeps_the_name():
    g = parse_egif('*x (= x "a") (P x)')
    x, e = _on(g, "P"), _edge(g, "=")
    (a,) = set(g.nu[e]) - {x}
    move = Move("RETRACT_LIGATURE", (x, a), g.sheet)
    kept = _edit(g, drop=(x, e), hooks={(_edge(g, "P"), 0): a})
    lost = _edit(g, drop=(a, e))
    assert _status(g, move, kept) == ACCEPTED
    assert _status(g, move, lost) == REJECTED


# -- extending a ligature (Lemma 16.2, p.172) ------------------------------------

def _extend_case():
    g = parse_egif("*x *z (P x) (Q z)")
    x = _on(g, "P")
    return g, x, _on(g, "Q"), Move("EXTEND_LIGATURE", (x,), g.sheet)


def test_an_extension_may_take_any_connected_shape():
    """"A new, arbitrarily connected network of LoIs" (p.172)."""
    g, x, _z, move = _extend_case()
    s = g.sheet
    one = _edit(g, vertices=[("n1", None, s)], edges=[("i1", "=", (x, "n1"), s)])
    path = _edit(g, vertices=[("n1", None, s), ("n2", None, s)],
                 edges=[("i1", "=", (x, "n1"), s), ("i2", "=", ("n1", "n2"), s)])
    triangle = _edit(g, vertices=[("n1", None, s), ("n2", None, s)],
                     edges=[("i1", "=", (x, "n1"), s), ("i2", "=", ("n1", "n2"), s),
                            ("i3", "=", ("n2", x), s)])
    loop = _edit(g, edges=[("i1", "=", (x, x), s)])       # V′ = ∅
    for h in (one, path, triangle, loop):
        assert _status(g, move, h) == ACCEPTED
        assert _equivalent(g, h)


def test_an_extension_reaches_no_vertex_that_was_already_there():
    """ν′(e′) ∈ ({v} ∪ V′)²: a fresh edge to the bystander asserts x = z."""
    g, x, z, move = _extend_case()
    s = g.sheet
    h = _edit(g, vertices=[("n1", None, s)],
              edges=[("i1", "=", (x, "n1"), s), ("i2", "=", ("n1", z), s)])
    assert _status(g, move, h) == REJECTED
    assert not _equivalent(g, h)


def test_an_extension_stays_in_the_context_of_its_vertex():
    g = parse_egif("*x (P x) ~[ (Q x) ]")
    x, cut = _on(g, "P"), next(iter(g.Cut)).id
    h = _edit(g, vertices=[("n1", None, cut)], edges=[("i1", "=", (x, "n1"), cut)])
    assert _status(g, Move("EXTEND_LIGATURE", (x,), g.sheet), h) == REJECTED


def test_every_fresh_vertex_of_an_extension_is_joined_to_the_old_one():
    """vΘv′ for each v′ ∈ V′."""
    g, x, _z, move = _extend_case()
    s = g.sheet
    h = _edit(g, vertices=[("n1", None, s)], edges=[("i1", "=", (x, x), s)])
    assert _status(g, move, h) == REJECTED


def test_an_extension_adds_no_name():
    g, x, _z, move = _extend_case()
    s = g.sheet
    h = _edit(g, vertices=[("n1", "a", s)], edges=[("i1", "=", (x, "n1"), s)])
    assert _status(g, move, h) == REJECTED


def test_an_extension_adds_something_and_moves_nothing():
    g, x, _z, move = _extend_case()
    s = g.sheet
    assert _status(g, move, g) == REJECTED
    # Fresh vertex, fresh link — and P's hook carried over to it: a split.
    moved = _edit(g, vertices=[("n1", None, s)], edges=[("i1", "=", (x, "n1"), s)],
                  hooks={(_edge(g, "P"), 0): "n1"})
    assert _status(g, move, moved) == REJECTED


# -- rearranging a ligature (Def 16.4, Cor 16.5, p.174-175) ----------------------

def _under_a_cut():
    """``x = y`` on the sheet; ``x = u`` only under a cut."""
    g = parse_egif("*x *y *u (= x y) ~[ (= x u) ]")
    (on_sheet,) = [e for e in g.nu if g.get_context(e) == g.sheet]
    (in_cut,) = [e for e in g.nu if g.get_context(e) != g.sheet]
    (x,) = set(g.nu[on_sheet]) & set(g.nu[in_cut])
    (y,) = set(g.nu[on_sheet]) - {x}
    (u,) = set(g.nu[in_cut]) - {x}
    return g, x, y, u, on_sheet


def test_a_rearrangement_touches_only_the_ligature_named():
    """The step the kernel certified until 2026-11-29: ``u`` is joined to
    {x, y} under the cut and not on the sheet, and the result joins it there."""
    g, x, y, u, _e = _under_a_cut()
    h = _edit(g, edges=[("i1", "=", (u, x), g.sheet)])
    assert not _equivalent(g, h)
    assert _status(g, Move("REARRANGE_LIGATURE", (x, y), g.sheet), h) == REJECTED


def test_the_engine_rearranges_the_ligature_named_and_no_more():
    g, x, y, u, _e = _under_a_cut()
    h, certificate = certify(g, Act("ligature", "REARRANGE_LIGATURE", (x, y), g.sheet))
    assert certificate.status == ACCEPTED
    assert _equivalent(g, h)
    assert not [e for e in h.nu if h.get_context(e) == h.sheet and u in h.nu[e]]


def test_a_rearrangement_may_turn_an_edge_round():
    g, x, y, _z, e = _three()
    h = _edit(g, drop=(e,), edges=[("i1", "=", (y, x) if g.nu[e] == (x, y) else (x, y), g.sheet)])
    assert _status(g, Move("REARRANGE_LIGATURE", (x, y), g.sheet), h) == ACCEPTED


def test_a_rearrangement_may_replace_the_ligature_by_a_larger_or_a_smaller_one():
    """"The ligature (W,F) is replaced by a new ligature (W′,F′)" — any
    connected one, every hook landing on a vertex of it (p.174)."""
    g, x, y, _z, e = _three()
    move = Move("REARRANGE_LIGATURE", (x, y), g.sheet)
    s = g.sheet
    larger = _edit(g, drop=(e,), vertices=[("n", None, s)],
                   edges=[("i1", "=", (x, "n"), s), ("i2", "=", ("n", y), s)])
    smaller = _edit(g, drop=(y, e), hooks={(_edge(g, "Q"), 0): x})
    for h in (larger, smaller):
        assert _status(g, move, h) == ACCEPTED
        assert _equivalent(g, h)


def test_a_rearrangement_may_move_a_hook_within_the_ligature_and_not_off_it():
    g, x, y, z, _e = _three()
    move = Move("REARRANGE_LIGATURE", (x, y), g.sheet)
    assert _status(g, move, _edit(g, hooks={(_edge(g, "Q"), 0): x})) == ACCEPTED
    assert _status(g, move, _edit(g, hooks={(_edge(g, "Q"), 0): z})) == REJECTED


def test_a_rearrangement_keeps_the_ligature_connected():
    g, x, y, _z, e = _three()
    assert _status(g, Move("REARRANGE_LIGATURE", (x, y), g.sheet), _edit(g, drop=(e,))) == REJECTED


def test_a_rearrangement_keeps_the_names():
    """§24.4 (p.275): "as long as we do not change the set of its labels"."""
    g = parse_egif('*x (= x "a") (P x)')
    x, e = _on(g, "P"), _edge(g, "=")
    (a,) = set(g.nu[e]) - {x}
    move = Move("REARRANGE_LIGATURE", (x, a), g.sheet)
    turned = _edit(g, drop=(e,), edges=[("i1", "=", g.nu[e][::-1], g.sheet)])
    nameless = _edit(g, drop=(a, e))
    assert _status(g, move, turned) == ACCEPTED
    assert _status(g, move, nameless) == REJECTED


def test_a_rearrangement_may_leave_the_shape_as_it_was():
    """Cor 16.5 says the graphs are equivalent, never that F′ differs from F."""
    g, x, y, _z, _e = _three()
    assert _status(g, Move("REARRANGE_LIGATURE", (x, y), g.sheet), g) == ACCEPTED


def test_an_identity_loop_under_a_cut_is_no_part_of_the_ligature():
    """A ligature (W, F) is placed in a context c "i.e., ctx(w) = c = ctx(f) for
    all w ∈ W and f ∈ F" (p.173, p.174). A loop on x that stands under a cut
    is not one of F's edges: it is an edge outside the ligature, incident
    with it, and stays. Until 2026-11-29 the engine counted it as an edge of
    the ligature in the wrong context and refused both moves — a lawful move
    refused, on a shape of five elements that no tier held."""
    g = parse_egif("*x *y (= x y) ~[ (= x x) ]")
    (joining,) = [e for e in g.nu if g.get_context(e) == g.sheet]
    (loop,) = [e for e in g.nu if g.get_context(e) != g.sheet]
    (x,) = set(g.nu[loop])
    (y,) = set(g.nu[joining]) - {x}
    for rule in ("RETRACT_LIGATURE", "REARRANGE_LIGATURE"):
        assert dau_kernel.legal(g, Move(rule, (x, y), g.sheet))[0]
        h, certificate = certify(g, Act("ligature", rule, (x, y), g.sheet))
        assert certificate.status == ACCEPTED
        assert loop in h.nu and h.get_context(loop) != h.sheet      # the loop stays where it was
        assert _equivalent(g, h)
    retracted, _ = certify(g, Act("ligature", "RETRACT_LIGATURE", (x, y), g.sheet))
    (kept,) = [v.id for v in retracted.V]
    assert retracted.nu[loop] == (kept, kept)


def test_the_kernel_s_builders_agree_with_the_graphs_built_here():
    """The constructors the kernel-only semantic test evaluates, held once
    each to a graph built by hand."""
    g, x, y, _z, e = _three()
    q = _edge(g, "Q")
    merged = _edit(g, drop=(y, e), hooks={(q, 0): x})
    assert same_graph(dau_kernel.merge_into(g, x, y, e), merged)
    assert same_graph(dau_kernel.retract_ligature(g, (x, y), x), merged)
    assert same_graph(dau_kernel.move_branch(g, q, 0, x), _edit(g, hooks={(q, 0): x}))
    s = g.sheet
    assert same_graph(
        dau_kernel.split_vertex(g, y, ((q, 0),), s),
        _edit(g, vertices=[("n", None, s)], edges=[("i", "=", (y, "n"), s)], hooks={(q, 0): "n"}))
    assert same_graph(
        dau_kernel.extend_ligature(g, x, 2, ((0, 1), (1, 2))),
        _edit(g, vertices=[("n1", None, s), ("n2", None, s)],
              edges=[("i1", "=", (x, "n1"), s), ("i2", "=", ("n1", "n2"), s)]))
    assert same_graph(
        dau_kernel.rearrange_ligature(g, (x, y), (None,), (), {(_edge(g, "P"), 0): 0, (q, 0): 0}),
        _edit(g, drop=(x, y, e), vertices=[("n", None, s)],
              hooks={(_edge(g, "P"), 0): "n", (q, 0): "n"}))
