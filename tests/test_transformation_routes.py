"""Route contract for ``POST /transform/apply`` — the engine path, end to end.

This route had **no test at all**, which is why a live defect sat in it: INS
reported success and changed nothing. The route parsed the user's EGIF, handed
the rule a ``selected_subgraph`` of ids belonging to that *parsed* graph, and
the engine's insertion only ever inserted ids literally prefixed
``"new_vertex_"`` or ``"inserted_"`` — so every real id fell through,
``inserted_elements`` stayed empty, and the API answered ``success: true`` over
an unchanged graph. Fixed 2026-09-20 by routing INS through
``rule_interaction.insert_from_egif``, the canonical implementation the
interaction protocol and the Endoporeutic Game engine already share.

The tests below assert on the graph the route actually produces, never on the
success flag alone — the flag was the thing that lied.
"""

from __future__ import annotations

import pytest

from egif_generator_dau import generate_egif
from egif_parser_dau import parse_egif

fastapi = pytest.importorskip("fastapi", reason="needs the 'web' extra")
from fastapi.testclient import TestClient  # noqa: E402

from web_api.main import app  # noqa: E402
from web_api.services.session_manager import get_session_manager  # noqa: E402


@pytest.fixture
def client():
    return TestClient(app)


def _session(egif: str) -> tuple[str, object]:
    """A session holding ``egif``; returns (session_id, egi)."""
    egi = parse_egif(egif)
    return get_session_manager().create_session(egi, None), egi


def _apply(client, session_id, rule, **params):
    return client.post("/api/transform/apply", json={
        "session_id": session_id, "rule": rule, "parameters": params,
    }).json()


def _current(session_id) -> str:
    return generate_egif(get_session_manager().get_session(session_id).current_egi)


def test_ins_actually_inserts_the_content_into_a_negative_area(client):
    """The headline: the graph must change, not merely be reported as changed."""
    sid, egi = _session('~[ (Q "b") ]')
    cut = sorted(c.id for c in egi.Cut)[0]
    before = _current(sid)

    body = _apply(client, sid, "INS", egif_content='(P "a")', target_area=cut)

    assert body["success"] is True, body.get("error")
    after = _current(sid)
    assert after != before, (
        f"the route reported success and the graph did not change: {after!r}")
    assert "(P " in after, f"inserted content missing from {after!r}"


def test_ins_into_a_positive_area_is_refused(client):
    """Insertion is weakening under a negation — the sheet is not negative."""
    sid, egi = _session('~[ (Q "b") ]')
    before = _current(sid)

    body = _apply(client, sid, "INS", egif_content='(P "a")', target_area=egi.sheet)

    assert body["success"] is False
    assert _current(sid) == before, "a refused move must not change the graph"


def test_ins_with_invalid_egif_is_refused_before_anything_changes(client):
    sid, _egi = _session('~[ (Q "b") ]')
    before = _current(sid)

    body = _apply(client, sid, "INS", egif_content="(((not egif")

    assert body["success"] is False
    assert body["error"]["code"] == "PARSE_ERROR"
    assert _current(sid) == before


def test_ins_with_no_content_is_refused_rather_than_a_silent_no_op(client):
    """The exact shape of the defect: no content used to read as success."""
    sid, egi = _session('~[ (Q "b") ]')
    cut = sorted(c.id for c in egi.Cut)[0]
    before = _current(sid)

    body = _apply(client, sid, "INS", egif_content="", target_area=cut)

    assert body["success"] is False, (
        "an INS with nothing to insert must refuse, not report success")
    assert _current(sid) == before


def test_dc_plus_wraps_the_sheet(client):
    """A second rule through the same route, so the fix is not INS-shaped luck."""
    sid, egi = _session('(P "a")')
    body = _apply(client, sid, "DC+", target_area=egi.sheet)
    assert body["success"] is True, body.get("error")
    assert _current(sid) == '~[ ~[ (P "a") ] ]'


def test_an_unknown_session_is_reported_not_crashed(client):
    body = _apply(client, "no-such-session", "DC+")
    assert body["success"] is False
    assert body["error"]["code"] == "SESSION_NOT_FOUND"


def test_era_of_a_line_hooked_inside_a_cut_is_refused_and_nothing_changes(client):
    """Until 2026-11-26 this route answered success and ``~[ ]``: naming the
    line of ``(P *x) ~[ (Q x) ]`` erased P, the line, and Q from inside the
    cut — a satisfiable graph made a contradiction. A vertex named without
    its edges is refused now (Phase 3 item 4; Dau Def 12.10, p.134)."""
    sid, egi = _session('(P *x) ~[ (Q x) ]')
    vertex = next(iter(egi.V)).id
    before = _current(sid)

    body = _apply(client, sid, "ERA", selected_elements=[vertex])

    assert body["success"] is False
    assert "not a closed subgraph" in body["error"]["message"]
    assert _current(sid) == before


def test_era_of_a_line_with_its_edges_named_is_applied(client):
    sid, egi = _session('(P *x) (Q x) (S "a")')
    vertex = next(v.id for v in egi.V if v.is_generic)
    edges = [e for e, vs in egi.nu.items() if vertex in vs]

    refused = _apply(client, sid, "ERA", selected_elements=[vertex])
    assert refused["success"] is False
    for edge in edges:
        assert edge in refused["error"]["message"]      # it says what to add

    body = _apply(client, sid, "ERA", selected_elements=[vertex, *edges])
    assert body["success"] is True, body.get("error")
    assert _current(sid) == '(S "a")'


# -- a cut names everything in it (Phase 3 item 6) ----------------------------

def _cut_holding(egi, rel):
    return next(c.id for c in egi.Cut
                if any(egi.rel.get(x) == rel for x in egi.area[c.id]))


def test_dc_plus_of_a_cut_named_with_its_contents_is_the_cut(client):
    """Until 2026-11-27 this route refused the selection ("contains elements
    not in target area"): a cut named with some of its contents names the cut
    (Dau Def 12.10, p.134)."""
    sid, egi = _session('(P "a") ~[ (Q "b") ]')
    cut = _cut_holding(egi, "Q")
    inside = next(x for x in egi.area[cut] if egi.rel.get(x) == "Q")

    body = _apply(client, sid, "DC+", selected_elements=[cut, inside],
                  target_area=egi.sheet)

    assert body["success"] is True, body.get("error")
    assert _current(sid) == '(P "a") ~[ ~[ ~[ (Q "b") ] ] ]'


def test_it_minus_of_a_cut_judges_everything_in_it(client):
    """``~[ (Q "b") (T "e") ]`` is no copy of ``~[ (Q "b") ]``. Until
    2026-11-27 this route, given the cut and its Q edge, matched those two
    against the original and erased the cut with the T edge in it. And named
    the cut alone, it refused a cut that IS a copy."""
    sid, egi = _session('~[ (Q "b") ] ~[ (S "d") ~[ (Q "b") (T "e") ] ]')
    outer = _cut_holding(egi, "S")
    inner = next(x for x in egi.area[outer] if x in egi.area)
    q = next(x for x in egi.area[inner] if egi.rel.get(x) == "Q")
    before = _current(sid)
    for selection in ([inner, q], [inner]):
        body = _apply(client, sid, "IT-", selected_elements=selection, target_area=outer)
        assert body["success"] is False
        assert _current(sid) == before

    sid, egi = _session('~[ (Q *x) ] ~[ (S "d") ~[ (Q *y) ] ]')
    outer = _cut_holding(egi, "S")
    inner = next(x for x in egi.area[outer] if x in egi.area)
    body = _apply(client, sid, "IT-", selected_elements=[inner], target_area=outer)
    assert body["success"] is True, body.get("error")
    assert len(get_session_manager().get_session(sid).current_egi.Cut) == 2


def test_it_minus_of_a_copy_on_its_original_s_own_line_is_refused_by_name(client):
    """R13 (2026-11-28). The two cuts hook the one "b", which stands on the
    sheet with the original: one iteration would have copied the name, so
    this is not one deiteration. Until the ruling the route erased the cut.
    The refusal names the derived rule that performs the move; this route
    does not offer it."""
    sid, egi = _session('~[ (Q "b") ] ~[ (S "d") ~[ (Q "b") ] ]')
    outer = _cut_holding(egi, "S")
    inner = next(x for x in egi.area[outer] if x in egi.area)
    before = _current(sid)
    body = _apply(client, sid, "IT-", selected_elements=[inner], target_area=outer)
    assert body["success"] is False and "DEITERATE_JOINED" in body["error"]["message"]
    assert _current(sid) == before


def test_it_plus_of_elements_in_two_areas_is_refused(client):
    """Until 2026-11-27 this route copied the element standing in one of the
    two areas and dropped the other."""
    sid, egi = _session('(P "a") ~[ (Q "b") ] ~[ (S "d") ~[ (U "f") ] ]')
    middle, target = _cut_holding(egi, "S"), _cut_holding(egi, "U")
    p = next(x for x in egi.area[egi.sheet] if egi.rel.get(x) == "P")
    s = next(x for x in egi.area[middle] if egi.rel.get(x) == "S")
    before = _current(sid)

    body = _apply(client, sid, "IT+", selected_elements=[p, s], target_area=target)

    assert body["success"] is False
    assert "one context" in body["error"]["message"]
    assert _current(sid) == before


# -- IT- finds an original in the candidate's own context (Phase 3 item 7) ----

def test_it_minus_of_a_copy_beside_its_original(client):
    """Until 2026-11-27 this route refused to deiterate a copy standing beside
    its original ("No structurally identical subgraph found in nest of cuts"):
    it searched the areas enclosing the candidate and not the candidate's own
    (Dau Def 15.2, p.164, 166). A subgraph is still not its own original."""
    sid, egi = _session('~[ (Rain) ] ~[ (Rain) ]')
    cut = sorted(c.id for c in egi.Cut)[0]
    body = _apply(client, sid, "IT-", selected_elements=[cut], target_area=egi.sheet)
    assert body["success"] is True, body.get("error")
    assert _current(sid) == '~[ (Rain) ]'

    sid, egi = _session('~[ (Rain) ]')
    cut = next(c.id for c in egi.Cut)
    body = _apply(client, sid, "IT-", selected_elements=[cut], target_area=egi.sheet)
    assert body["success"] is False
    assert _current(sid) == '~[ (Rain) ]'


def test_a_step_the_kernel_rejects_is_refused_by_name_and_the_graph_stands(client, monkeypatch):
    """Phase 4 of the conformance arc (2026-11-28): the door raises when the
    kernel rejects the engine's result, and this route answers
    ``CALCULUS_VIOLATION`` over an unchanged graph."""
    import dau_kernel

    sid, egi = _session('(P "a")')
    before = _current(sid)
    monkeypatch.setattr(dau_kernel, "check_step", lambda *_a, **_k: dau_kernel.StepCheck(
        dau_kernel.REJECTED, "the result differs from the licensed change (this test's)"))
    body = _apply(client, sid, "DC+", selected_elements=sorted(egi.nu), target_area=egi.sheet)
    assert body["success"] is False
    assert body["error"]["code"] == "CALCULUS_VIOLATION"
    assert _current(sid) == before
