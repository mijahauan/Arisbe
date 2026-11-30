"""The kernel's comparison of a result with a licensed result: settled by the
names the two graphs share before anything is searched.

``dau_kernel.same_graph`` asked one question one way: full isomorphism, found
by VF2. A rule changes little, and both the engine and the kernel build their
result from the same source graph and keep the names of what they do not
touch — so the map that sends every shared name to itself, and pairs off the
few fresh elements, is almost always the isomorphism. Checking one given map
is a reading of the definition; nothing is searched.

Why it matters. On 2026-11-29 a full run of the suite stood for two hours in
one test, ``test_vault_world``'s long run, inside VF2: the kernel was checking
a constant-identity step on a model graph of 72 elements, eight of them empty
cuts that nothing tells apart, and the two graphs WERE isomorphic. VF2 pairs
candidates in the order its sets hand them over; an early wrong pairing is
found out only after every arrangement of the interchangeable cuts beneath it
has been tried. The order follows minted ids, so the same step took a
hundredth of a second in most processes and did not finish in others — five
runs of twenty-four exceeded 330 s, and two of five on the tree before this
arc took three minutes where ten seconds is usual. The pair, written out and
read back, compared in 0.01 s under every hash seed tried.

The search remains the answer wherever the names do not settle it: two graphs
that share no names, or a result with more fresh elements than are worth
pairing off by hand.
"""
import itertools

import pytest
from frozendict import frozendict

import dau_kernel
import world_scroll
from calculus_certify import Act, certify
from calculus_run import MODES, graphs_for
from calculus_rules import GENERATORS, moves
from dau_kernel import ACCEPTED, REJECTED, Move, check_step, legal, same_graph
from egi_core_dau import Edge, RelationalGraphWithCuts, Vertex
from egif_parser_dau import parse_egif


def _no_search(monkeypatch):
    def searched(*_a, **_k):
        raise AssertionError("the kernel searched for an isomorphism")
    monkeypatch.setattr(dau_kernel, "_isomorphic_by_search", searched)


def _rebuilt(g, **changes):
    fields = dict(V=g.V, E=g.E, nu=g.nu, sheet=g.sheet, Cut=g.Cut, area=g.area, rel=g.rel,
                  sort=g.sort, quotation=g.quotation)
    fields.update(changes)
    return RelationalGraphWithCuts(**fields)


# -- the map is a proof ---------------------------------------------------------

def test_a_graph_is_itself_by_its_own_names(monkeypatch):
    _no_search(monkeypatch)
    g = parse_egif('*x (P x) ~[ (Q x "a") ~[ (R x) ] ] ~[ ] ~[ ]')
    assert same_graph(g, g)


def test_a_step_whose_result_keeps_its_names_is_accepted_without_a_search(monkeypatch):
    """Each rule here leaves fresh elements on both sides — the kernel's and
    the engine's carry different names — and few enough to pair off."""
    _no_search(monkeypatch)
    g = parse_egif('*x (P x) ~[ (Q x) ] ~[ ] ~[ ] ~[ ]')
    (p,) = [e for e in g.nu if g.rel[e] == "P"]
    (x,) = [v.id for v in g.V]
    for act in (Act("engine", "DC+", (p,), g.sheet),
                Act("engine", "ERA", (p,), g.sheet),
                Act("engine", "HEAVY_DOT", (), g.sheet),
                Act("ligature", "EXTEND_LIGATURE", (x,), g.sheet)):
        _h, certificate = certify(g, act)
        assert certificate.status == ACCEPTED, (act.rule, certificate)


def test_the_second_licensed_form_is_found_without_refuting_the_first(monkeypatch):
    """A constant-identity link may be scribed either way round. When the
    result is the second form, the first is not refuted by a search before
    the second is looked at."""
    _no_search(monkeypatch)
    g = parse_egif('(P "a") ~[ *y (Q y) ] ~[ ] ~[ ]')
    (y,) = [v for v in g.V if v.is_generic]         # the parser keeps one name on one line
    g = _rebuilt(g, V=frozenset(g.V - {y}) | {Vertex(y.id, label="a", is_generic=False)})
    (outer,) = [v.id for v in g.V if v.id != y.id]
    inner = y.id
    m = Move("CONSTANT_IDENTITY", (outer, inner), g.get_context(inner))
    forms = dau_kernel.acceptable(g, m)
    assert len(forms) == 2 and not dau_kernel._same_keeping_names(forms[0], forms[1])
    for h in forms:
        assert check_step(g, m, h).status == ACCEPTED


def test_a_large_insertion_is_paired_by_what_its_elements_are(monkeypatch):
    """Nine names and eight edges in one inserted cell: the kernel's copy and
    the engine's share no name, and 9! pairings of the vertices alone are not
    read. Each fresh element is told from the others by its constant, its
    relation and what it hooks, so one pairing is proposed and checked."""
    _no_search(monkeypatch)
    g = parse_egif('~[ ~[ (P "a") ] ~[ ] ~[ ] ]')
    (world,) = [c.id for c in g.Cut if g.get_context(c.id) == g.sheet]
    cell = "~[ " + " ".join(f'(dated "j{k}" "d{k}")' for k in range(4)) + ' (in "j0" "log") ]'
    h, certificate = certify(g, Act("protocol", "INS", (), world, cell))
    assert certificate.status == ACCEPTED and len(h.V) == len(g.V) + 9


def test_interchangeable_fresh_elements_are_paired_every_way_while_that_is_few(monkeypatch):
    """Three isolated vertices in an inserted cut are one class of three: six
    pairings, each read. Seven are 5,040, and the search is asked (below)."""
    _no_search(monkeypatch)
    g = parse_egif('~[ ~[ (P "a") ] ~[ ] ]')
    (world,) = [c.id for c in g.Cut if g.get_context(c.id) == g.sheet]
    _h, certificate = certify(g, Act("protocol", "INS", (), world, "~[ *x *y *z ]"))
    assert certificate.status == ACCEPTED


# -- and is checked, never assumed ----------------------------------------------

def _twins():
    g = parse_egif('*x *y (R x y) ~[ (P x) ] ~[ (S y "a") ]')
    (r,) = [e for e in g.nu if g.rel[e] == "R"]
    (p,) = [e for e in g.nu if g.rel[e] == "P"]
    x, y = g.nu[r]
    return g, r, p, x, y


def test_shared_names_with_another_argument_order_are_not_the_same_graph():
    g, r, _p, x, y = _twins()
    h = _rebuilt(g, nu=frozendict({**g.nu, r: (y, x)}))
    assert not dau_kernel._same_keeping_names(g, h) and not same_graph(g, h)


def test_shared_names_with_an_element_in_another_area_are_not_the_same_graph():
    g, _r, p, _x, _y = _twins()
    home = g.get_context(p)
    area = {a: set(xs) for a, xs in g.area.items()}
    area[home].discard(p)
    area[g.sheet].add(p)
    h = _rebuilt(g, area=frozendict({a: frozenset(xs) for a, xs in area.items()}))
    assert not dau_kernel._same_keeping_names(g, h) and not same_graph(g, h)


def test_shared_names_with_another_relation_or_constant_are_not_the_same_graph():
    g, r, _p, _x, _y = _twins()
    renamed = _rebuilt(g, rel=frozendict({**g.rel, r: "T"}))
    assert not dau_kernel._same_keeping_names(g, renamed) and not same_graph(g, renamed)
    (a,) = [v for v in g.V if v.label == "a"]
    other = _rebuilt(g, V=frozenset(g.V - {a}) | {Vertex(a.id, label="b", is_generic=False)})
    assert not dau_kernel._same_keeping_names(g, other) and not same_graph(g, other)


def test_shared_names_with_another_sort_are_not_the_same_graph():
    g, _r, _p, x, _y = _twins()
    h = g.with_sort(x, "proposition")
    assert not dau_kernel._same_keeping_names(g, h) and not same_graph(g, h)


def test_a_missing_element_is_not_paired_with_nothing():
    g, _r, p, _x, _y = _twins()
    h = dau_kernel.remove(g, [p])
    assert not dau_kernel._same_keeping_names(g, h) and not same_graph(g, h)
    assert not dau_kernel._same_keeping_names(h, g)


# -- the search is still the answer where names do not settle it -----------------

def test_two_parses_of_one_text_share_no_names_and_are_one_graph():
    text = '*x (P x) ~[ (Q x "a") ~[ (R x) ] ]'
    g, h = parse_egif(text), parse_egif(text)
    assert not ({v.id for v in g.V} & {v.id for v in h.V})
    assert same_graph(g, h)


def test_more_fresh_elements_than_are_paired_by_hand_go_to_the_search(monkeypatch):
    """Seven fresh vertices on each side is 5,040 pairings; the names say
    nothing, and the search is asked."""
    g = parse_egif("*a *b *c *d *e *f *g")
    h = parse_egif("*a *b *c *d *e *f *g")
    assert not dau_kernel._same_keeping_names(g, h)
    calls = []
    real = dau_kernel._isomorphic_by_search
    monkeypatch.setattr(dau_kernel, "_isomorphic_by_search",
                        lambda a, b: calls.append(1) or real(a, b))
    assert same_graph(g, h) and calls == [1]


def test_what_the_names_settle_the_search_agrees_with():
    """Over every legal move on the stress graphs, two licensed forms of one
    move are the same graph by names only if the search says so too."""
    mode = MODES["default"]
    seen = by_names = 0
    for _name, g in graphs_for(mode, "S"):
        for rule in GENERATORS:
            for m in itertools.islice(moves(rule, g, "S"), 40):
                if legal(g, m)[0] is not True:
                    continue
                try:
                    forms = dau_kernel.acceptable(g, m) or []
                except ValueError:
                    continue
                for f, h in itertools.combinations_with_replacement(forms[:3], 2):
                    seen += 1
                    if dau_kernel._same_keeping_names(f, h):
                        by_names += 1
                        assert dau_kernel._isomorphic_by_search(f, h), (rule, m)
    assert seen > 200 and by_names > 100


# -- the case that stood for two hours -------------------------------------------

def test_the_model_loop_s_certificates_are_settled_by_names(monkeypatch):
    """Admitting facts about a known individual, and retracting one, on a
    resident model with scars: the constant join's and the erasure's
    certificates, where the long run stood. None reaches the search."""
    _no_search(monkeypatch)
    g, _scroll = world_scroll.wrap_m(parse_egif('(P "a")'))
    for fact in ('(Q "a")', '(R "a" "b")', '(S "b")', '(T "c")', '(U "a" "c")'):
        g, derivation = world_scroll.enlarge_m_recorded(g, fact)
        assert derivation[0] == "INS"
    for relation, labels in (("Q", ["a"]), ("S", ["b"]), ("T", ["c"])):
        g, derivation = world_scroll.retract_from_m(g, relation=relation, labels=labels)
        assert derivation[0] == "ERA"
    scroll = world_scroll.find_world_scroll(g)
    assert len(scroll.hold_ids) >= 3            # the scars that nothing tells apart
    g, derivation = world_scroll.enlarge_m_recorded(g, '(V "a" "b")')
    assert "CONSTANT_IDENTITY" in derivation and "MERGE_VERTICES" in derivation
