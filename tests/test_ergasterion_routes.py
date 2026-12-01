"""
Tests for the Ergasterion (workshop) web routes.

Ergasterion is the composition mode in the Organon / Ergasterion /
Agon trio.  Unlike Organon (read-only) and the legacy transformations
route (snapshot-style undo/redo), an Ergasterion session carries a
**Peircean reasoning chain**: a base state (the chosen context) plus
an accumulating sequence of rule applications, each justified by a
Dau rule.  Everything here is regime 1 — drawn but not asserted — so
the §3.3 correspondence invariant is suspended at the corpus-record
boundary.  A graph leaves the workshop for the corpus only by being a
style-only reprojection of an attested graph, or by being tested
through Agon; there is **no direct workshop→corpus route** (the old
``/promote`` was retired 2026-06-06 — see memory
project-mode-contract-ergasterion-output).  The corpus-record §3.3
mechanism itself (``save_uod_with_chain``) is covered by
``tests/test_chain_persistence.py``.

This file pins down the contract:

1. **Session lifecycle** — open with empty_sheet, open with corpus
   UoD, invalid base refused, get/discard endpoints work.
2. **Rule application via RuleInteraction** — a valid rule advances
   the chain; an invalid rule returns the protocol's refusal cleanly.
3. **Chain accumulates** — multiple applies produce a chain whose
   step_count matches.
4. **Regime-1 drafts don't fire the corpus-record §3.3 hook** —
   during ``/apply``, the ``tomos_service.save_uod`` /
   ``tomos_service.load_uod`` boundary contexts are NOT observed in
   the attestation hook (only the per-render
   ``layout_service.generate_layout`` context, which is a separate
   render-time check).
5. **Move-by-move navigation** — a loaded UoD's worked sequence
   hydrates into the session; any state renders on demand.
6. **Branch-on-edit** — applying from an earlier state forks a branch
   (the original line is intact); branches are switchable.
7. **Scratch store** — a workshop line saves to / lists from / reopens
   from / deletes from the regime-1 scratch store (never the corpus).
8. **HTML viewer** — GET /ergasterion serves a workshop page.
"""

import sys
from pathlib import Path
from typing import List

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import correspondence_attestation
from layout_dto import LayoutDTO
import tomos_service
from tomos_service import TomosService
from web_api import main as web_main
from web_api.routes import ergasterion as ergasterion_route
from web_api.services import layout_service
from web_api.services.ergasterion_session_manager import (
    ErgasterionSessionManager,
)
from certificate_record import RULE_VERSION


TOMOS_ROOT = Path(__file__).parent.parent / "tomos"


# --------------------------------------------------------------------------- #
# Fixtures                                                                    #
# --------------------------------------------------------------------------- #


@pytest.fixture
def client():
    return TestClient(web_main.app)


@pytest.fixture
def isolated_tomos(tmp_path, monkeypatch):
    """Redirect the Ergasterion route's TomosService singleton to a tmp dir.

    Without this, promote endpoints would write into the real corpus.
    We seed the temp tomos with a copy of one real UoD so we have a
    base-state-from-corpus to work with.
    """
    tmp_tomos = tmp_path / "tomos"
    tmp_tomos.mkdir(parents=True)
    fresh = TomosService(tmp_tomos)

    # Seed: load a small real UoD and re-save it into the tmp tomos.
    real_service = TomosService(TOMOS_ROOT)
    uod_ids = [u["uod_id"] for u in real_service.list_uods()]
    # Prefer a deliberately small one
    seed_candidates = ["alpha_man_mortal", "peirce_modus_ponens"]
    seed_id = next((c for c in seed_candidates if c in uod_ids), uod_ids[0])
    seed_uod = real_service.load_uod(seed_id)
    assert seed_uod is not None
    fresh.save_uod(seed_uod)

    # Reset the route's singleton + the session manager so each test
    # starts clean.  Bind a single manager instance so successive
    # calls within the test see the same sessions.
    isolated_manager = ErgasterionSessionManager()
    monkeypatch.setattr(ergasterion_route, "_tomos_service", fresh)
    monkeypatch.setattr(
        ergasterion_route,
        "get_ergasterion_session_manager",
        lambda: isolated_manager,
    )
    return {
        "service": fresh,
        "seed_id": seed_id,
        "tomos_root": tmp_tomos,
        "session_manager": isolated_manager,
    }


@pytest.fixture
def fresh_session_manager(monkeypatch):
    """For tests that don't need an isolated tomos, still reset the manager.

    Sessions persist across tests via a module-level singleton; this
    keeps tests independent.
    """
    fresh = ErgasterionSessionManager()
    monkeypatch.setattr(
        ergasterion_route,
        "get_ergasterion_session_manager",
        lambda: fresh,
    )
    return fresh


# --------------------------------------------------------------------------- #
# Helpers                                                                     #
# --------------------------------------------------------------------------- #


def _open_session(client, base_source: str):
    response = client.post(
        "/ergasterion/sessions", json={"base_source": base_source}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True, body.get("error")
    return body["data"]


def _fix_graph(client, sid: str):
    """Cross gate ① so the six rules apply.  An empty sheet now opens as
    *clay* (composing phase, spec §4); the fixing is itself a recorded
    ``compose.fix_graph`` chain step, so step counts include it."""
    body = client.post(f"/ergasterion/sessions/{sid}/fix-graph", json={}).json()
    assert body["success"] is True, body.get("error")
    return body["data"]


def _open_fixed(client, base_source: str = "empty_sheet"):
    """Open a session and immediately fix the (possibly empty) graph —
    the shortest path to a deriving session for rule-application tests."""
    data = _open_session(client, base_source)
    return _fix_graph(client, data["session_id"])


# --------------------------------------------------------------------------- #
# 1. Session lifecycle                                                        #
# --------------------------------------------------------------------------- #


def test_open_session_with_empty_sheet(client, fresh_session_manager):
    """Opening with empty_sheet returns a session anchored at an empty graph."""
    data = _open_session(client, "empty_sheet")
    assert data["session_id"]
    assert data["base_source"] == "empty_sheet"
    assert data["base_source_uod_id"] is None
    assert data["egi_summary"]["vertex_count"] == 0
    assert data["egi_summary"]["edge_count"] == 0
    assert data["egi_summary"]["cut_count"] == 0
    assert data["chain"]["step_count"] == 0
    assert data["chain"]["initial_state_id"] == data["chain"]["current_state_id"]
    # An empty sheet opens as clay — the composing phase (spec §4).
    assert data["phase"] == "composing"


def test_open_session_with_corpus_uod(client, isolated_tomos):
    """Opening with uod:<id> uses that UoD's current EGI as the base state."""
    seed_id = isolated_tomos["seed_id"]
    data = _open_session(client, f"uod:{seed_id}")
    assert data["base_source"] == f"uod:{seed_id}"
    assert data["base_source_uod_id"] == seed_id
    assert data["chain"]["step_count"] == 0
    # A corpus UoD's EGI is already a fixed graph — the workshop opens
    # deriving against it (no composing phase to cross).
    assert data["phase"] == "deriving"
    # The base state's drawing was rendered — that means render-time
    # §3.3 attestation passed.  We just sanity-check it's non-trivial.
    assert data["egi_summary"]["vertex_count"] >= 0
    assert isinstance(data["svg"], str) and data["svg"].startswith("<")


# --------------------------------------------------------------------------- #
# Closure preview (2b)                                                        #
# --------------------------------------------------------------------------- #


def test_closure_preview_cut_pulls_in_contents(client, isolated_tomos):
    """Selecting a cut closes to include all its contents (the user's point:
    a cut travels with its enclosed sub-graph)."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    intro = data["introspection"]
    cuts = [eid for eid, e in intro["elements"].items() if e["type"] == "cut"]
    assert cuts, "seed UoD is expected to contain at least one cut"

    def has_direct_contents(cut):
        return any(e.get("area") == cut for e in intro["elements"].values())

    target = next((c for c in cuts if has_direct_contents(c)), cuts[0])
    resp = client.post(
        f"/ergasterion/sessions/{sid}/closure",
        json={"selected_elements": [target]},
    )
    assert resp.status_code == 200
    d = resp.json()["data"]
    assert target in d["closed_subgraph"]
    assert set(d["selection"]).issubset(set(d["closed_subgraph"]))
    if has_direct_contents(target):
        assert len(d["added_elements"]) >= 1  # contents pulled in


def test_closure_preview_empty_selection_is_trivially_closed(client, isolated_tomos):
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    resp = client.post(
        f"/ergasterion/sessions/{sid}/closure", json={"selected_elements": []}
    )
    d = resp.json()["data"]
    assert d["closed_subgraph"] == [] and d["added_elements"] == []
    assert d["is_closed"] is True


def test_closure_preview_unknown_session_is_clean_error(client, fresh_session_manager):
    resp = client.post(
        "/ergasterion/sessions/no-such/closure", json={"selected_elements": []}
    )
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "SESSION_NOT_FOUND"


# --------------------------------------------------------------------------- #
# Deiteration-original justification (2c-ii)                                  #
# --------------------------------------------------------------------------- #


def test_deiteration_original_returns_justification_shape(client, isolated_tomos):
    """The IT- justification endpoint returns the governing-original contract
    (found / valid / original_elements / message) without changing state.

    Asked of every edge of the seed graph, in a fixed order. Until 2026-11-30
    it asked of whichever edge the introspection listed first, which follows
    set order: on some runs that was a copy hooked onto its original's line —
    previewed since R24 as the derived rule, five certified steps — and on
    others an edge that is a copy of nothing, so the suite's certificate tally
    differed from run to run by those five."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    intro = data["introspection"]
    edges = sorted(eid for eid, e in intro["elements"].items() if e["type"] == "edge")
    assert edges, "the seed graph has no edge to ask about"
    for edge in edges:
        resp = client.post(
            f"/ergasterion/sessions/{sid}/deiteration-original",
            json={"selected_elements": [edge]},
        )
        assert resp.status_code == 200
        d = resp.json()["data"]
        assert {"found", "valid", "original_elements", "message"}.issubset(d.keys())
        assert isinstance(d["original_elements"], list)
    after = client.get(f"/ergasterion/sessions/{sid}").json()["data"]
    assert after["introspection"] == intro, "asking changed the session's graph"


def test_deiteration_original_unknown_session_is_clean_error(client, fresh_session_manager):
    resp = client.post(
        "/ergasterion/sessions/no-such/deiteration-original",
        json={"selected_elements": []},
    )
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "SESSION_NOT_FOUND"


def test_open_session_refuses_invalid_base(client, fresh_session_manager):
    """A bogus base_source returns INVALID_BASE_SOURCE, not a 500."""
    response = client.post(
        "/ergasterion/sessions", json={"base_source": "nonsense"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "INVALID_BASE_SOURCE"


def test_open_session_with_unknown_uod(client, isolated_tomos):
    """Opening from a non-existent UoD returns UOD_NOT_FOUND cleanly."""
    response = client.post(
        "/ergasterion/sessions", json={"base_source": "uod:does-not-exist"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "UOD_NOT_FOUND"


def test_get_session_returns_current_state(client, fresh_session_manager):
    """GET /ergasterion/sessions/{id} re-renders and returns the current state."""
    opened = _open_session(client, "empty_sheet")
    sid = opened["session_id"]

    response = client.get(f"/ergasterion/sessions/{sid}")
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["data"]["session_id"] == sid


def test_discard_session(client, fresh_session_manager):
    """DELETE removes the session; subsequent GET returns SESSION_NOT_FOUND."""
    opened = _open_session(client, "empty_sheet")
    sid = opened["session_id"]

    delete_response = client.delete(f"/ergasterion/sessions/{sid}")
    assert delete_response.json()["success"] is True

    get_response = client.get(f"/ergasterion/sessions/{sid}")
    body = get_response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "SESSION_NOT_FOUND"


# --------------------------------------------------------------------------- #
# 2. Rule application                                                         #
# --------------------------------------------------------------------------- #


def test_apply_dc_plus_on_empty_sheet(client, fresh_session_manager):
    """DC+ with no selection inserts an empty double cut on the sheet.

    This is the easiest happy-path rule application: ``RuleInteraction``
    accepts an empty selection and produces an empty double-cut on the
    sheet.  We use it to verify the apply pipeline works end-to-end
    without needing a real corpus subgraph.
    """
    opened = _open_fixed(client, "empty_sheet")
    sid = opened["session_id"]

    response = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "DC+", "parameters": {"selected_elements": []}},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True, body.get("error")

    data = body["data"]
    # A DC+ on empty creates two cuts (outer and inner) and no V/E.
    assert data["egi_summary"]["cut_count"] == 2
    # Steps: [compose.fix_graph (gate ①), DC+].
    assert data["chain"]["step_count"] == 2
    assert data["chain"]["steps"][-1]["rule_name"] == "DC+"
    # The chain's current state advanced past initial.
    assert data["chain"]["initial_state_id"] != data["chain"]["current_state_id"]


def test_apply_unknown_rule(client, fresh_session_manager):
    """An unknown rule name returns UNKNOWN_RULE, not a 500."""
    opened = _open_session(client, "empty_sheet")
    sid = opened["session_id"]

    response = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "WHACKY", "parameters": {}},
    )
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] == "UNKNOWN_RULE"


def test_apply_invalid_parameters_returns_precondition_failure(
    client, fresh_session_manager
):
    """Invalid parameters surface RuleInteraction's precondition message."""
    opened = _open_fixed(client, "empty_sheet")
    sid = opened["session_id"]

    # DC- requires selecting exactly one cut that contains exactly one
    # inner cut.  On an empty graph, no such cut exists; the protocol
    # refuses cleanly.
    response = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={
            "rule": "DC-",
            "parameters": {"selected_elements": ["nonexistent-cut-id"]},
        },
    )
    body = response.json()
    assert body["success"] is False
    assert body["error"]["code"] in (
        "RULE_PRECONDITION_FAILED",
        "RULE_APPLY_FAILED",
    )
    assert body["error"]["rule"] == "DC-"


# --------------------------------------------------------------------------- #
# 3. Chain accumulates                                                        #
# --------------------------------------------------------------------------- #


def test_chain_accumulates_across_multiple_applies(client, fresh_session_manager):
    """Two successive applies extend the chain (after the gate-① step)."""
    opened = _open_fixed(client, "empty_sheet")
    sid = opened["session_id"]

    # Step 1: DC+ on empty sheet → 2 cuts.
    r1 = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "DC+", "parameters": {"selected_elements": []}},
    )
    assert r1.json()["success"], r1.json().get("error")

    # Step 2: another DC+ on the same sheet → 4 cuts total.
    r2 = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "DC+", "parameters": {"selected_elements": []}},
    )
    body2 = r2.json()
    assert body2["success"], body2.get("error")

    assert body2["data"]["chain"]["step_count"] == 3
    assert [s["rule_name"] for s in body2["data"]["chain"]["steps"]] == [
        "compose.fix_graph", "DC+", "DC+",
    ]
    assert body2["data"]["egi_summary"]["cut_count"] == 4


# --------------------------------------------------------------------------- #
# 4. Regime-1 drafts do NOT fire the corpus-record §3.3 hook                  #
# --------------------------------------------------------------------------- #


def test_apply_does_not_fire_corpus_record_attestation(
    client, fresh_session_manager, monkeypatch
):
    """During /apply, no ``tomos_service.save_uod`` attestation context fires.

    Regime-1 work means the chain is not yet a public corpus record —
    so the save-boundary §3.3 hook must not be triggered by apply.
    The render-time hook (``layout_service.generate_layout``) WILL
    fire because we still render the new state, but that's a separate
    correspondence check and does not constitute corpus assertion.
    """
    observed_contexts: List[str] = []
    real_attest = correspondence_attestation.attest_correspondence

    def _spy(egi, dto, *, context=None):
        observed_contexts.append(context or "")
        return real_attest(egi, dto, context=context)

    monkeypatch.setattr(tomos_service, "attest_correspondence", _spy)
    monkeypatch.setattr(layout_service, "attest_correspondence", _spy)

    opened = _open_fixed(client, "empty_sheet")
    sid = opened["session_id"]

    observed_contexts.clear()  # ignore open/gate-time render attestation
    response = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "DC+", "parameters": {"selected_elements": []}},
    )
    assert response.json()["success"], response.json().get("error")

    save_ctxs = [c for c in observed_contexts if "tomos_service.save_uod" in c]
    load_ctxs = [c for c in observed_contexts if "tomos_service.load_uod" in c]
    render_ctxs = [
        c for c in observed_contexts if "layout_service.generate_layout" in c
    ]

    assert not save_ctxs, (
        f"regime-1 apply fired corpus-record save attestation: {save_ctxs}"
    )
    assert not load_ctxs, (
        f"regime-1 apply fired corpus-record load attestation: {load_ctxs}"
    )
    # Render-time attestation is expected — sanity check it ran so we
    # know the spy is wired correctly.
    assert render_ctxs, (
        f"render-time attestation did not fire on apply; spy may be miswired"
    )


# --------------------------------------------------------------------------- #
# Corpus assertion is no longer a workshop route                              #
# --------------------------------------------------------------------------- #
# The direct ``/promote`` route was retired (2026-06-06): a graph reaches the
# corpus only by being tested through Agon or as a style-only reprojection of an
# attested graph (§3.3 attests correspondence, not truth).  The corpus-record
# §3.3 mechanism (``save_uod_with_chain`` refusing a drifted final state with no
# files on disk) is covered by ``tests/test_chain_persistence.py``.  Workshop
# output paths are tested above (move navigation, branch-on-edit, scratch).


# --------------------------------------------------------------------------- #
# HTML viewer                                                                 #
# --------------------------------------------------------------------------- #


def test_ergasterion_index_serves_html(client):
    """GET /ergasterion serves the workshop page (which is the regime-1 UI)."""
    response = client.get("/ergasterion")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "Ergasterion" in response.text


# --------------------------------------------------------------------------- #
# Manual Settle ④b — regime-3 presentation touch-up (/adjust)                 #
# --------------------------------------------------------------------------- #


def _adjust(client, sid, body):
    resp = client.post(f"/ergasterion/sessions/{sid}/adjust", json=body)
    assert resp.status_code == 200
    return resp.json()


def test_adjust_move_vertex_is_pure_presentation(client, isolated_tomos):
    """Moving a (sheet) vertex updates only the drawing: the EGI, the chain,
    and the rest of the graph are untouched, and the new position reflects the
    nudge exactly."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    vpos = data["layout_dto"]["vertex_positions"]
    vid, old = next(iter(vpos.items()))
    dx, dy = 37.0, -21.0

    out = _adjust(client, sid, {"operation": "move_vertex", "vertex_id": vid,
                                "dx": dx, "dy": dy})
    assert out["success"] is True, out.get("error")
    d = out["data"]

    new = d["layout_dto"]["vertex_positions"][vid]
    assert new["x"] == pytest.approx(old["x"] + dx)
    assert new["y"] == pytest.approx(old["y"] + dy)

    # Pure presentation: no chain step recorded, EGI summary unchanged.
    assert d["chain"]["step_count"] == data["chain"]["step_count"]
    assert d["egi_summary"] == data["egi_summary"]


def test_adjust_move_predicate_is_pure_presentation(client, isolated_tomos):
    """Moving a predicate (edge/relation label) updates only the drawing — the
    capability the workshop previously lacked entirely."""
    uod_id = _seed_egif_uod(isolated_tomos, "~[ (P *x) ]", "adj_move_pred")
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]
    ppos = data["layout_dto"]["predicate_positions"]
    pid, old = next(iter(ppos.items()))
    dx, dy = 4.0, 3.0

    out = _adjust(client, sid, {"operation": "move_predicate", "predicate_id": pid,
                                "dx": dx, "dy": dy})
    assert out["success"] is True, out.get("error")
    d = out["data"]
    new = d["layout_dto"]["predicate_positions"][pid]
    assert new["x"] == pytest.approx(old["x"] + dx)
    assert new["y"] == pytest.approx(old["y"] + dy)
    # Pure presentation: no chain step, recorded as a tagged delta.
    assert d["chain"]["step_count"] == data["chain"]["step_count"]
    assert d["presentation_deltas"][-1]["op"] == "move_predicate"


def test_adjust_move_cut_translates_cut_and_contents(client, isolated_tomos):
    """Dragging a cut body translates the cut and everything inside it."""
    uod_id = _seed_egif_uod(isolated_tomos, "~[ (P *x) ] (Q *y)", "adj_move_cut")
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]
    cut_bounds = data["layout_dto"]["cut_bounds"]
    cid, cb = next(iter(cut_bounds.items()))
    dx, dy = -3.0, -3.0

    out = _adjust(client, sid, {"operation": "move_cut", "cut_id": cid,
                                "dx": dx, "dy": dy})
    assert out["success"] is True, out.get("error")
    nb = out["data"]["layout_dto"]["cut_bounds"][cid]
    assert nb["min_x"] == pytest.approx(cb["min_x"] + dx)
    assert nb["max_y"] == pytest.approx(cb["max_y"] + dy)
    assert out["data"]["presentation_deltas"][-1]["op"] == "move_cut"


def test_adjust_reshape_cut_to_equal_bounds_is_accepted(client, isolated_tomos):
    """A reshape that preserves the bounds is accepted and re-rendered — proves
    the reshape_cut dispatch + attest + render path end-to-end without relying
    on fragile geometry.  (Geometric reshape semantics are pinned in
    tests/test_presentation_ops.py.)"""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    cut_bounds = data["layout_dto"]["cut_bounds"]
    cid, b = next(iter(cut_bounds.items()))

    out = _adjust(client, sid, {"operation": "reshape_cut", "cut_id": cid,
                                "bounds": dict(b)})
    assert out["success"] is True, out.get("error")
    got = out["data"]["layout_dto"]["cut_bounds"][cid]
    for k in ("min_x", "min_y", "max_x", "max_y"):
        assert got[k] == pytest.approx(b[k])
    # Pure presentation: EGI unchanged.
    assert out["data"]["egi_summary"] == data["egi_summary"]


def test_adjust_reshape_that_breaks_correspondence_is_refused(client, isolated_tomos):
    """The attestation backstop: a reshape can satisfy presentation_ops' own
    membership guards yet still break §3.3 (e.g. enlarging a cut so a ligature
    newly crosses it).  attest_and_render catches that and the route refuses
    cleanly — either as a local Regime3Violation or as a correspondence
    violation.  Appearance is free; it may never change the logic."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    cut_bounds = data["layout_dto"]["cut_bounds"]
    intro = data["introspection"]["elements"]

    # A cut with contents on the sheet, grown by a large margin — big enough to
    # sweep across neighbouring geometry (a ligature and/or sibling element).
    cid = next(
        c for c in cut_bounds
        if any(e.get("area") == c for e in intro.values())
    )
    b = cut_bounds[cid]
    big = {"min_x": b["min_x"] - 400, "min_y": b["min_y"] - 400,
           "max_x": b["max_x"] + 400, "max_y": b["max_y"] + 400}

    out = _adjust(client, sid, {"operation": "reshape_cut", "cut_id": cid,
                                "bounds": big})
    assert out["success"] is False
    assert out["error"]["code"] in {"CORRESPONDENCE_VIOLATION", "REGIME3_VIOLATION"}
    # State preserved.
    after = client.get(f"/ergasterion/sessions/{sid}").json()["data"]
    assert after["egi_summary"] == data["egi_summary"]


def test_adjust_reshape_cut_refuses_expelling_contents(client, isolated_tomos):
    """Shrinking a cut to a pinpoint would push its contents out — refused as a
    Regime3Violation (appearance is free, but it may not change the logic)."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    cut_bounds = data["layout_dto"]["cut_bounds"]
    intro = data["introspection"]["elements"]

    # A cut that actually has contents.
    with_contents = next(
        cid for cid in cut_bounds
        if any(e.get("area") == cid for e in intro.values())
    )
    b = cut_bounds[with_contents]
    cx = (b["min_x"] + b["max_x"]) / 2
    cy = (b["min_y"] + b["max_y"]) / 2
    tiny = {"min_x": cx - 1, "min_y": cy - 1, "max_x": cx + 1, "max_y": cy + 1}

    out = _adjust(client, sid, {"operation": "reshape_cut",
                                "cut_id": with_contents, "bounds": tiny})
    assert out["success"] is False
    assert out["error"]["code"] == "REGIME3_VIOLATION"

    # State preserved: a fresh GET still renders the unshrunk graph.
    after = client.get(f"/ergasterion/sessions/{sid}").json()["data"]
    assert after["egi_summary"] == data["egi_summary"]


def test_adjust_unknown_operation_is_clean_error(client, isolated_tomos):
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    out = _adjust(client, sid, {"operation": "teleport_cut"})
    assert out["success"] is False
    assert out["error"]["code"] == "ADJUST_BAD_REQUEST"


def test_adjust_unknown_session_is_clean_error(client, fresh_session_manager):
    resp = client.post(
        "/ergasterion/sessions/no-such/adjust",
        json={"operation": "move_vertex", "vertex_id": "v", "dx": 1, "dy": 1},
    )
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "SESSION_NOT_FOUND"


def test_parent_nudge_inherits_into_child_state_render(client, isolated_tomos):
    """Increment 3 — chain inheritance: a vertex nudged at the parent state is
    still drawn nudged at the child state (a survivor across the step), without
    re-authoring.  Proven against a clean control session that applies the same
    move with no nudge: the only difference at the child's cold render is the
    inherited offset.

    The nudge is aimed toward the centre of the vertex's child-state cut so it
    stays placeable there — DC+ re-boxes the vertex into a tight double cut, and
    a nudge that would push it out of that cut is *correctly* dropped at replay
    (the regime boundary holds); that drop is not what this test is about."""
    seed = f"uod:{isolated_tomos['seed_id']}"

    # Control: open → apply DC+ (wraps contents; the vertex survives) → read the
    # child's cold base position + the cut the vertex now sits in.
    ctl = _open_session(client, seed)
    csid = ctl["session_id"]
    vid, _ = next(iter(ctl["layout_dto"]["vertex_positions"].items()))
    assert _apply(client, csid, "DC+")["success"] is True
    ctl_tip = client.get(f"/ergasterion/sessions/{csid}").json()["data"]
    base = ctl_tip["layout_dto"]["vertex_positions"][vid]
    cut_bounds = ctl_tip["layout_dto"]["cut_bounds"]

    # Deepest cut strictly containing the vertex = its area cut (smallest such).
    containing = [
        b for b in cut_bounds.values()
        if b["min_x"] < base["x"] < b["max_x"] and b["min_y"] < base["y"] < b["max_y"]
    ]
    assert containing, "DC+ should have boxed the vertex into a cut"
    inner = min(containing, key=lambda b: (b["max_x"] - b["min_x"]) * (b["max_y"] - b["min_y"]))
    cx = (inner["min_x"] + inner["max_x"]) / 2
    cy = (inner["min_y"] + inner["max_y"]) / 2
    # A quarter-step toward the cut centre stays strictly inside it.
    dx, dy = 0.25 * (cx - base["x"]), 0.25 * (cy - base["y"])

    # Treatment: open → nudge the vertex at the parent (on the open sheet) →
    # apply the same DC+ → read the child's cold render.  Nothing authored at
    # the child, yet it inherits the parent's nudge.
    trt = _open_session(client, seed)
    tsid = trt["session_id"]
    _adjust(client, tsid, {"operation": "move_vertex", "vertex_id": vid,
                           "dx": dx, "dy": dy})
    assert _apply(client, tsid, "DC+")["success"] is True
    trt_tip = client.get(f"/ergasterion/sessions/{tsid}").json()["data"]
    assert trt_tip["presentation_deltas"] == []  # child authored nothing
    moved = trt_tip["layout_dto"]["vertex_positions"][vid]

    assert moved["x"] == pytest.approx(base["x"] + dx)
    assert moved["y"] == pytest.approx(base["y"] + dy)


def test_adjust_records_a_tagged_delta_in_the_payload(client, isolated_tomos):
    """A Settle ④b nudge is now *recorded* (not only applied to the live DTO):
    the session payload carries it as a tagged, replayable delta — the seed of
    persistence and of the delta-as-dataset study path."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    assert data["presentation_deltas"] == []  # none yet

    vid, _old = next(iter(data["layout_dto"]["vertex_positions"].items()))
    out = _adjust(client, sid, {"operation": "move_vertex", "vertex_id": vid,
                                "dx": 25.0, "dy": 10.0})
    deltas = out["data"]["presentation_deltas"]
    assert len(deltas) == 1
    rec = deltas[0]
    assert rec["op"] == "move_vertex"
    assert rec["params"]["vertex_id"] == vid
    # Tagged with the target's structural description (the generalization handle).
    assert rec["target"].get("kind") == "vertex"


def test_recorded_delta_survives_a_full_re_render(client, isolated_tomos):
    """The consumption side end-to-end: after a nudge, GET /sessions/{id}
    rebuilds the layout from scratch (a full ELK pass) yet replays the recorded
    delta over it, so the hand-adjustment is *not* lost to the re-layout."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    vid, old = next(iter(data["layout_dto"]["vertex_positions"].items()))
    dx, dy = 33.0, -18.0

    adjusted = _adjust(client, sid, {"operation": "move_vertex", "vertex_id": vid,
                                     "dx": dx, "dy": dy})
    moved = adjusted["data"]["layout_dto"]["vertex_positions"][vid]

    # Re-render from scratch (no client-supplied geometry).
    rer = client.get(f"/ergasterion/sessions/{sid}").json()
    assert rer["success"] is True, rer.get("error")
    after = rer["data"]["layout_dto"]["vertex_positions"][vid]

    # The delta replayed over the fresh base → same nudged position as the adjust.
    assert after["x"] == pytest.approx(moved["x"])
    assert after["y"] == pytest.approx(moved["y"])
    assert after["x"] == pytest.approx(old["x"] + dx)
    assert after["y"] == pytest.approx(old["y"] + dy)


def _seed_egif_uod(isolated_tomos, egif: str, uod_id: str):
    """Save a plain (synchronic) UoD built from *egif* into the isolated tomos,
    so a session can open a base graph with a known structure."""
    from datetime import datetime, timezone
    from universe_of_discourse import (
        UniverseOfDiscourse, UoDMetadata, UoDType, UoDCategory,
    )
    from egif_parser_dau import parse_egif as _parse

    when = datetime(2026, 6, 6, tzinfo=timezone.utc)
    meta = UoDMetadata(
        uod_id=uod_id, uod_type=UoDType.STANDALONE, name=uod_id,
        description="extrapolation test", category=UoDCategory.CANONICAL_PATTERN,
        created=when, last_modified=when,
    )
    uod = UniverseOfDiscourse(metadata=meta, current_egi=_parse(egif))
    isolated_tomos["service"].save_uod(uod)
    return uod_id


def test_extrapolate_query_generalizes_nudge_to_sibling(client, isolated_tomos):
    """Increment 4 (extrapolation, scale 1) reaches the workshop: with
    ``?extrapolate=true`` a single recorded ``move_vertex`` nudge generalizes to
    an *untouched* structural sibling in the same render — while the default GET
    leaves that sibling exactly where the base layout put it (opt-in; the stored
    deltas are never mutated)."""
    uod_id = _seed_egif_uod(isolated_tomos, "(P *x) (Q *y)", "extrap_two_v")
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]

    base_pos = data["layout_dto"]["vertex_positions"]
    assert len(base_pos) == 2
    nudged, sibling = list(base_pos.keys())
    sib_base = base_pos[sibling]

    # Nudge exactly one vertex.
    _adjust(client, sid, {"operation": "move_vertex", "vertex_id": nudged,
                          "dx": 0.0, "dy": 40.0})

    # Plain re-render: only the nudged vertex moved; the sibling stayed put.
    plain = client.get(f"/ergasterion/sessions/{sid}").json()["data"]
    plain_sib = plain["layout_dto"]["vertex_positions"][sibling]
    assert plain_sib["y"] == pytest.approx(sib_base["y"])

    # Extrapolating re-render: the sibling (same kind + polarity, untouched)
    # inherits the generalized translation.
    extr = client.get(
        f"/ergasterion/sessions/{sid}?extrapolate=true"
    ).json()["data"]
    extr_sib = extr["layout_dto"]["vertex_positions"][sibling]
    assert extr_sib["y"] == pytest.approx(sib_base["y"] + 40.0)

    # Opt-in only: the recorded delta stream is unchanged (still the one nudge).
    assert len(extr["presentation_deltas"]) == 1


def test_move_vertex_reanchors_predicate_hook(client, isolated_tomos):
    """After moving a vertex, the predicate-side ligature endpoint is re-derived
    to face the line's new direction (not left frozen) — the attachment-point
    fix, end-to-end through /adjust."""
    uod_id = _seed_egif_uod(isolated_tomos, "(P *x)", "reanchor_one")
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]
    lig0 = data["layout_dto"]["ligature_paths"][0]
    hook_before = lig0["points"][0]
    vid = lig0["vertex_id"]

    out = _adjust(client, sid, {"operation": "move_vertex", "vertex_id": vid,
                                "dx": 0.0, "dy": 120.0})
    lig1 = out["data"]["layout_dto"]["ligature_paths"][0]
    # The hook moved (re-anchored), and the vertex-side endpoint tracks the vertex.
    assert lig1["points"][0]["y"] != pytest.approx(hook_before["y"])
    assert lig1["points"][-1]["y"] == pytest.approx(
        out["data"]["layout_dto"]["vertex_positions"][vid]["y"])


def test_direction_query_overrides_reading_axis(client, isolated_tomos):
    """?direction=DOWN re-orients a render without mutating the stored style —
    sibling-heavy structure that stacks vertically under RIGHT spreads wide."""
    uod_id = _seed_egif_uod(
        isolated_tomos, "(P *x) (Q *y) (R *z) (S *w)", "dir_four")
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]

    def ratio(payload):
        vb = payload["layout_dto"]["viewport_bounds"]
        return (vb["max_y"] - vb["min_y"]) / (vb["max_x"] - vb["min_x"])

    right = client.get(f"/ergasterion/sessions/{sid}?direction=RIGHT").json()["data"]
    down = client.get(f"/ergasterion/sessions/{sid}?direction=DOWN").json()["data"]
    assert ratio(right) > 1.0
    assert ratio(down) < 1.0


def test_extrapolate_query_honored_by_state_navigation_route(client, isolated_tomos):
    """The scale-1→2 bridge reaches the move-by-move navigator: GET
    /sessions/{id}/states/{state_id}?extrapolate=true generalizes the state's
    effective nudges to untouched siblings (extrapolation iterates *that*
    state's EGI, so a fresh element matching an inherited intent is covered)."""
    uod_id = _seed_egif_uod(isolated_tomos, "(P *x) (Q *y)", "extrap_state_two_v")
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]
    state_id = data["chain"]["current_state_id"]

    base_pos = data["layout_dto"]["vertex_positions"]
    nudged, sibling = list(base_pos.keys())
    sib_base = base_pos[sibling]

    _adjust(client, sid, {"operation": "move_vertex", "vertex_id": nudged,
                          "dx": 0.0, "dy": 35.0})

    # Plain navigation render: sibling unmoved.
    plain = client.get(
        f"/ergasterion/sessions/{sid}/states/{state_id}"
    ).json()["data"]
    assert plain["layout_dto"]["vertex_positions"][sibling]["y"] == \
        pytest.approx(sib_base["y"])

    # Extrapolating navigation render: sibling inherits the generalized nudge.
    extr = client.get(
        f"/ergasterion/sessions/{sid}/states/{state_id}?extrapolate=true"
    ).json()["data"]
    assert extr["layout_dto"]["vertex_positions"][sibling]["y"] == \
        pytest.approx(sib_base["y"] + 35.0)


# --------------------------------------------------------------------------- #
# Move-by-move navigation (load + step through a worked sequence)             #
# --------------------------------------------------------------------------- #


def _seed_chain_uod(isolated_tomos):
    """Build a real 2-step chain (beta modus ponens) and save it into the
    isolated tomos so a workshop can open it as a base with a sequence."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    from build_beta_modus_ponens_chain import build_beta_modus_ponens_chain

    chain, uod = build_beta_modus_ponens_chain()
    isolated_tomos["service"].save_uod_with_chain(uod, chain)
    return uod.uod_id, chain


def test_open_uod_with_chain_hydrates_sequence(client, isolated_tomos):
    """Opening a UoD that carries a worked sequence loads the *whole* chain into
    the session (so it can be navigated), not just the final graph."""
    uod_id, chain = _seed_chain_uod(isolated_tomos)
    data = _open_session(client, f"uod:{uod_id}")
    # The session's chain mirrors the persisted sequence (2 moves).
    assert data["chain"]["step_count"] == len(chain.steps) == 2
    assert data["chain"]["initial_state_id"] == chain.initial_state_id
    # Canvas opens at the tip (the final graph).
    assert data["chain"]["current_state_id"] == chain.current_state_id


def test_open_uod_restores_persisted_presentation_deltas(client, isolated_tomos):
    """Increment 2b: regime-3 deltas saved beside a corpus UoD's chain are
    restored into the session when the UoD is reopened in the workshop."""
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
    from build_beta_modus_ponens_chain import build_beta_modus_ponens_chain

    chain, uod = build_beta_modus_ponens_chain()
    vid = next(iter(chain.current_egi.V)).id
    deltas = {chain.current_state_id: [
        {"op": "move_vertex",
         "params": {"vertex_id": vid, "dx": 6.0, "dy": 4.0},
         "target": {"kind": "vertex"}},
    ]}
    isolated_tomos["service"].save_uod_with_chain(uod, chain, deltas)

    data = _open_session(client, f"uod:{uod.uod_id}")
    restored = data["presentation_deltas"]  # current (tip) state's deltas
    assert len(restored) == 1
    assert restored[0]["op"] == "move_vertex"
    assert restored[0]["params"]["vertex_id"] == vid


def test_open_uod_without_chain_starts_empty_sequence(client, isolated_tomos):
    """A synchronic UoD (no persisted chain) still opens with a fresh 0-move
    sequence anchored at its current EGI (unchanged behaviour)."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    assert data["chain"]["step_count"] == 0
    assert data["chain"]["initial_state_id"] == data["chain"]["current_state_id"]


def test_render_any_state_in_sequence(client, isolated_tomos):
    """Each state in the loaded sequence renders on demand — the move-by-move
    navigator — with correct step_index / is_tip and a §3.3-attested drawing."""
    uod_id, chain = _seed_chain_uod(isolated_tomos)
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]

    # Base state (index 0) is not the tip.
    init = client.get(
        f"/ergasterion/sessions/{sid}/states/{chain.initial_state_id}"
    ).json()
    assert init["success"] is True, init.get("error")
    assert init["data"]["step_index"] == 0
    assert init["data"]["is_tip"] is False
    assert init["data"]["svg"].startswith("<")

    # The state after the first move.
    s1 = chain.steps[0].to_state_id
    mid = client.get(f"/ergasterion/sessions/{sid}/states/{s1}").json()["data"]
    assert mid["step_index"] == 1
    assert mid["is_tip"] is False

    # The tip.
    tip_id = chain.current_state_id
    tip = client.get(f"/ergasterion/sessions/{sid}/states/{tip_id}").json()["data"]
    assert tip["step_index"] == len(chain.steps)
    assert tip["is_tip"] is True


def test_render_unknown_state_is_clean_error(client, isolated_tomos):
    uod_id, _chain = _seed_chain_uod(isolated_tomos)
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]
    resp = client.get(f"/ergasterion/sessions/{sid}/states/no-such-state")
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "STATE_NOT_FOUND"


def test_render_state_unknown_session_is_clean_error(client, fresh_session_manager):
    resp = client.get("/ergasterion/sessions/no-such/states/s0")
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "SESSION_NOT_FOUND"


# --------------------------------------------------------------------------- #
# Branch-on-edit (the workshop is editable everywhere)                        #
# --------------------------------------------------------------------------- #


def _apply(client, sid, rule, parameters=None, from_state_id=None):
    body = {"rule": rule, "parameters": parameters or {}}
    if from_state_id is not None:
        body["from_state_id"] = from_state_id
    return client.post(f"/ergasterion/sessions/{sid}/apply", json=body).json()


def test_apply_at_tip_extends_active_line(client, fresh_session_manager):
    """A move applied at the tip extends the active line — no new branch."""
    data = _open_fixed(client, "empty_sheet")
    sid = data["session_id"]
    r1 = _apply(client, sid, "DC+")["data"]
    assert r1["chain"]["step_count"] == 2  # gate ① + DC+
    assert r1["branches"]["count"] == 1
    r2 = _apply(client, sid, "DC+")["data"]
    assert r2["chain"]["step_count"] == 3
    assert r2["branches"]["count"] == 1


def test_apply_from_earlier_state_forks_a_branch(client, fresh_session_manager):
    """Backing up and applying a move forks a new branch; the original line is
    left intact and the new branch becomes active."""
    data = _open_fixed(client, "empty_sheet")
    sid = data["session_id"]
    r1 = _apply(client, sid, "DC+")["data"]
    s1 = r1["chain"]["steps"][-1]["to_state_id"]
    _apply(client, sid, "DC+")  # active line now gate + 2 moves

    forked = _apply(client, sid, "DC+", from_state_id=s1)
    assert forked["success"] is True, forked.get("error")
    fd = forked["data"]
    assert fd["branches"]["count"] == 2
    # The new branch is active: gate + first DC+ (shared prefix) + the new one.
    assert fd["branches"]["active_branch"] == 1
    assert fd["chain"]["step_count"] == 3
    # The original line (branch 0) is untouched — still gate + 2 moves.
    assert fd["branches"]["branches"][0]["step_count"] == 3
    assert fd["branches"]["branches"][0]["active"] is False


def test_switch_branch_restores_a_line(client, fresh_session_manager):
    """Switching to another branch makes it active and re-renders its tip."""
    data = _open_fixed(client, "empty_sheet")
    sid = data["session_id"]
    r1 = _apply(client, sid, "DC+")["data"]
    s1 = r1["chain"]["steps"][-1]["to_state_id"]
    _apply(client, sid, "DC+")
    _apply(client, sid, "DC+", from_state_id=s1)  # fork → active = branch 1

    sw = client.post(
        f"/ergasterion/sessions/{sid}/branches/switch", json={"branch_index": 0}
    ).json()
    assert sw["success"] is True
    assert sw["data"]["branches"]["active_branch"] == 0
    assert sw["data"]["chain"]["step_count"] == 3


def test_switch_unknown_branch_is_clean_error(client, fresh_session_manager):
    data = _open_session(client, "empty_sheet")
    sid = data["session_id"]
    resp = client.post(
        f"/ergasterion/sessions/{sid}/branches/switch", json={"branch_index": 9}
    )
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "BRANCH_NOT_FOUND"


def test_apply_from_unknown_state_is_clean_error(client, fresh_session_manager):
    data = _open_fixed(client, "empty_sheet")
    sid = data["session_id"]
    out = _apply(client, sid, "DC+", from_state_id="no-such-state")
    assert out["success"] is False
    assert out["error"]["code"] == "STATE_NOT_FOUND"


# --------------------------------------------------------------------------- #
# Scratch store (regime-1 holding pen — not the corpus)                       #
# --------------------------------------------------------------------------- #


@pytest.fixture
def isolated_scratch(tmp_path, monkeypatch):
    """Redirect the route's scratch store to a tmp dir, with a fresh manager."""
    from web_api.services.scratch_store import ScratchStore
    store = ScratchStore(tmp_path / "scratch")
    monkeypatch.setattr(ergasterion_route, "_scratch_store", store)
    mgr = ErgasterionSessionManager()
    monkeypatch.setattr(
        ergasterion_route, "get_ergasterion_session_manager", lambda: mgr
    )
    return store


def test_scratch_save_list_open_delete_cycle(client, isolated_scratch):
    """A workshop line saves to scratch, lists, reopens as a session, deletes —
    regime-1 throughout (no §3.3 gate, never the corpus)."""
    data = _open_fixed(client, "empty_sheet")
    sid = data["session_id"]
    _apply(client, sid, "DC+")
    _apply(client, sid, "DC+")

    saved = client.post(
        f"/ergasterion/sessions/{sid}/save-to-scratch", json={"name": "my draft"}
    ).json()
    assert saved["success"] is True, saved.get("error")
    assert saved["data"]["step_count"] == 3  # gate ① + 2 moves
    scid = saved["data"]["scratch_id"]

    listing = client.get("/ergasterion/scratch").json()["data"]["drafts"]
    assert any(d["scratch_id"] == scid and d["name"] == "my draft" for d in listing)

    reopened = client.post(f"/ergasterion/scratch/{scid}/open").json()
    assert reopened["success"] is True
    assert reopened["data"]["base_source"] == f"scratch:{scid}"
    assert reopened["data"]["chain"]["step_count"] == 3
    # The draft's recorded gate ① replays into the phase: still deriving.
    assert reopened["data"]["phase"] == "deriving"

    deleted = client.delete(f"/ergasterion/scratch/{scid}").json()
    assert deleted["success"] is True
    assert client.get("/ergasterion/scratch").json()["data"]["drafts"] == []


def test_scratch_round_trips_presentation_deltas(client, isolated_tomos, isolated_scratch):
    """A regime-3 nudge travels with a scratch draft: save → reopen restores both
    the recorded delta and the *drawn* position it produced.  Persistence
    increment 2 — the deltas are saved with the EGI, not lost with the session."""
    data = _open_session(client, f"uod:{isolated_tomos['seed_id']}")
    sid = data["session_id"]
    vid, old = next(iter(data["layout_dto"]["vertex_positions"].items()))
    dx, dy = 28.0, -16.0

    moved = _adjust(client, sid, {"operation": "move_vertex", "vertex_id": vid,
                                  "dx": dx, "dy": dy})["data"]
    moved_pos = moved["layout_dto"]["vertex_positions"][vid]

    saved = client.post(
        f"/ergasterion/sessions/{sid}/save-to-scratch", json={"name": "nudged"}
    ).json()
    assert saved["success"] is True, saved.get("error")
    scid = saved["data"]["scratch_id"]

    reopened = client.post(f"/ergasterion/scratch/{scid}/open").json()
    assert reopened["success"] is True, reopened.get("error")
    d = reopened["data"]

    # The delta came back, tagged, keyed under the (restored) tip state.
    assert len(d["presentation_deltas"]) == 1
    assert d["presentation_deltas"][0]["op"] == "move_vertex"
    assert d["presentation_deltas"][0]["params"]["vertex_id"] == vid

    # And it was replayed: the reopened drawing shows the nudged position.
    after = d["layout_dto"]["vertex_positions"][vid]
    assert after["x"] == pytest.approx(moved_pos["x"])
    assert after["y"] == pytest.approx(moved_pos["y"])
    assert after["x"] == pytest.approx(old["x"] + dx)


def test_scratch_open_missing_is_clean_error(client, isolated_scratch):
    resp = client.post("/ergasterion/scratch/no-such/open")
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "SCRATCH_NOT_FOUND"


def test_scratch_delete_missing_is_clean_error(client, isolated_scratch):
    resp = client.delete("/ergasterion/scratch/no-such")
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "SCRATCH_NOT_FOUND"


def test_save_to_scratch_unknown_session_is_clean_error(client, isolated_scratch):
    resp = client.post(
        "/ergasterion/sessions/no-such/save-to-scratch", json={"name": "x"}
    )
    assert resp.status_code == 200
    assert resp.json()["error"]["code"] == "SESSION_NOT_FOUND"


# --------------------------------------------------------------------------- #
# Presentation-delta persistence — save a regime-3 arrangement to the corpus    #
# (the mode contract's style-only-reprojection path). Gap A (save) + Gap B      #
# (Organon renders with the saved deltas).                                      #
# --------------------------------------------------------------------------- #

def test_save_arrangement_persists_regime3_deltas_to_corpus(
        client, isolated_tomos, monkeypatch):
    from web_api.routes import organon as organon_route
    svc = isolated_tomos["service"]
    # Organon reads the same isolated corpus, so we can see the saved arrangement.
    monkeypatch.setattr(organon_route, "_tomos_service", svc)
    seed = isolated_tomos["seed_id"]

    egi = svc.load_uod(seed).current_egi
    vid = sorted(v.id for v in egi.V)[0]

    before = (client.get(f"/organon/uods/{seed}").json()
              ["data"]["layout_dto"]["vertex_positions"][vid])

    # Open the corpus graph in a workshop session and nudge the vertex (regime-3).
    sid = _open_session(client, f"uod:{seed}")["session_id"]
    adj = client.post(f"/ergasterion/sessions/{sid}/adjust", json={
        "operation": "move_vertex", "vertex_id": vid, "dx": 45, "dy": 33}).json()
    assert adj["success"], adj.get("error")

    # Save the arrangement back onto the corpus item.
    saved = client.post(f"/ergasterion/sessions/{sid}/save-arrangement").json()
    assert saved["success"], saved.get("error")
    assert saved["data"]["uod_id"] == seed and saved["data"]["deltas_saved"] >= 1

    # The corpus UoD now carries the regime-3 deltas (Gap A) ...
    assert svc.load_uod(seed).current_layout_deltas

    # ... and Organon renders with them — the vertex has moved (Gap B).
    after = (client.get(f"/organon/uods/{seed}").json()
             ["data"]["layout_dto"]["vertex_positions"][vid])
    assert (round(after["x"]), round(after["y"])) != (round(before["x"]), round(before["y"])), \
        f"deltas not applied on render: before={before} after={after}"


def test_save_arrangement_refuses_without_a_corpus_source(client, fresh_session_manager):
    # A scratch/empty session has no corpus origin to write an arrangement back to.
    sid = _open_session(client, "empty_sheet")["session_id"]
    r = client.post(f"/ergasterion/sessions/{sid}/save-arrangement").json()
    assert r["success"] is False
    assert r["error"]["code"] == "NO_SOURCE"


def test_save_arrangement_refuses_when_no_adjustment_was_made(client, isolated_tomos):
    # Opening a corpus graph but making no nudge → nothing to save.
    seed = isolated_tomos["seed_id"]
    sid = _open_session(client, f"uod:{seed}")["session_id"]
    r = client.post(f"/ergasterion/sessions/{sid}/save-arrangement").json()
    assert r["success"] is False
    assert r["error"]["code"] == "NO_ARRANGEMENT"


# --------------------------------------------------------------------------- #
# Rule-check — the dry-run legality preview (charter P5)                       #
# --------------------------------------------------------------------------- #


def test_rule_check_reports_all_six_and_never_mutates(client, fresh_session_manager):
    """The dry run returns a verdict per rule and leaves the session's chain
    untouched no matter how often it is called — prevent, don't punish."""
    opened = _open_fixed(client, "empty_sheet")
    sid = opened["session_id"]
    before = opened["chain"]["step_count"]

    for _ in range(3):
        body = client.post(
            f"/ergasterion/sessions/{sid}/rule-check",
            json={"parameters": {"selected_elements": []}},
        ).json()
        assert body["success"] is True, body.get("error")
        verdicts = {v["rule"]: v for v in body["data"]["verdicts"]}
        assert set(verdicts) == {"DC+", "DC-", "ERA", "INS", "IT+", "IT-"}
        # DC+ with an empty selection is the always-legal move.
        assert verdicts["DC+"]["legal"] is True
        # DC- on an empty sheet has no removable pair — illegal WITH a reason.
        assert verdicts["DC-"]["legal"] is False and verdicts["DC-"]["reason"]

    after = client.get(f"/ergasterion/sessions/{sid}").json()["data"]
    assert after["chain"]["step_count"] == before  # zero mutation


def test_rule_check_verdict_matches_the_apply(client, fresh_session_manager):
    """The dry run and the real apply agree — same walk, same engine.  A
    rule the check calls legal applies; one it refuses (with provided
    inputs) is refused by apply with the same family of reason."""
    opened = _open_fixed(client, "empty_sheet")
    sid = opened["session_id"]

    check = client.post(
        f"/ergasterion/sessions/{sid}/rule-check",
        json={"parameters": {"selected_elements": []}},
    ).json()["data"]["verdicts"]
    v = {x["rule"]: x for x in check}

    # Legal per check → apply succeeds.
    assert v["DC+"]["legal"] is True
    applied = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "DC+", "parameters": {"selected_elements": []}},
    ).json()
    assert applied["success"] is True

    # Illegal per check (bogus provided input) → apply refuses too.
    bad = {"selected_elements": ["nonexistent-cut-id"]}
    check2 = client.post(
        f"/ergasterion/sessions/{sid}/rule-check", json={"parameters": bad}
    ).json()["data"]["verdicts"]
    v2 = {x["rule"]: x for x in check2}
    assert v2["DC-"]["legal"] is False
    applied2 = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "DC-", "parameters": bad},
    ).json()
    assert applied2["success"] is False


def test_rule_check_reads_phase_as_reason_not_refusal(client, fresh_session_manager):
    """While composing (before gate ①) the check still answers 200 — every
    rule illegal with the phase as its worded reason (the check itself is
    never refused; it exists to explain)."""
    opened = _open_session(client, "empty_sheet")
    sid = opened["session_id"]
    assert opened["phase"] == "composing"

    body = client.post(
        f"/ergasterion/sessions/{sid}/rule-check", json={"parameters": {}}
    ).json()
    assert body["success"] is True
    assert body["data"]["phase"] == "composing"
    for v in body["data"]["verdicts"]:
        assert v["legal"] is False
        assert "gate" in v["reason"] or "fixed" in v["reason"]


def test_rule_check_unknown_session_and_state(client, fresh_session_manager):
    body = client.post(
        "/ergasterion/sessions/nope/rule-check", json={"parameters": {}}
    ).json()
    assert body["success"] is False and body["error"]["code"] == "SESSION_NOT_FOUND"

    opened = _open_fixed(client, "empty_sheet")
    sid = opened["session_id"]
    body = client.post(
        f"/ergasterion/sessions/{sid}/rule-check",
        json={"parameters": {}, "from_state_id": "not-a-state"},
    ).json()
    assert body["success"] is False and body["error"]["code"] == "STATE_NOT_FOUND"


# --------------------------------------------------------------------------- #
# ERA takes what is named; the closure is offered (R3, Phase 3 item 4)        #
# --------------------------------------------------------------------------- #


def _line_and_edges(data):
    elements = data["introspection"]["elements"]
    vertex = next(eid for eid, e in elements.items() if e["type"] == "vertex")
    edges = sorted(eid for eid, e in elements.items()
                   if e["type"] not in ("vertex", "cut"))
    return vertex, edges


def test_era_of_a_line_without_its_edges_is_refused_and_the_closure_offered(
        client, isolated_tomos):
    """The workshop route, end to end. Naming the line of ``(P *x) (Q x)``
    alone is not a closed sub-graph: the preview says so and offers the
    closure, the apply refuses with the same offer and changes nothing, and
    the offer — once it is the selection — is erased."""
    _seed_egif_uod(isolated_tomos, "(P *x) (Q x)", "era_offer")
    data = _open_session(client, "uod:era_offer")
    sid = data["session_id"]
    vertex, edges = _line_and_edges(data)
    assert len(edges) == 2

    preview = client.post(
        f"/ergasterion/sessions/{sid}/closure",
        json={"selected_elements": [vertex], "for_erasure": True},
    ).json()["data"]
    assert preview["refused_as_named"] is True
    assert preview["enlargement"] == edges
    assert preview["proposed_selection"] == sorted([vertex] + edges)

    refused = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "ERA", "parameters": {"selected_elements": [vertex]}},
    ).json()
    assert refused["success"] is False
    assert refused["error"]["code"] == "RULE_PRECONDITION_FAILED"
    assert "not a closed subgraph" in refused["error"]["message"]
    assert refused["error"]["proposed_selection"] == preview["proposed_selection"]

    applied = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "ERA",
              "parameters": {"selected_elements": preview["proposed_selection"]}},
    ).json()
    assert applied["success"] is True, applied.get("error")
    assert applied["data"]["introspection"]["elements"] == {}


def test_closure_preview_offers_nothing_for_a_rule_that_is_not_era(
        client, isolated_tomos):
    """The offer is ERA's. Without ``for_erasure`` the preview reports the
    closure as before and marks nothing refused."""
    _seed_egif_uod(isolated_tomos, "(P *x) (Q x)", "era_offer_2")
    data = _open_session(client, "uod:era_offer_2")
    vertex, _edges = _line_and_edges(data)
    preview = client.post(
        f"/ergasterion/sessions/{data['session_id']}/closure",
        json={"selected_elements": [vertex]},
    ).json()["data"]
    assert preview["refused_as_named"] is False
    assert preview["proposed_selection"] is None


def test_it_plus_copies_a_line_as_named_and_the_closure_is_offered(
        client, isolated_tomos):
    """IT+ iterates what is named (the author's ruling R12, 2026-11-26):
    Dau's iteration copies a subgraph that need not be closed, so the line of
    ``(P *x) (Q x)`` named alone is copied as a bare line. The preview says
    so and offers the closure; either selection applies, to different graphs.
    """
    from egif_parser_dau import parse_egif
    from dau_kernel import same_graph

    _seed_egif_uod(isolated_tomos, "(P *x) (Q x)", "it_offer")
    data = _open_session(client, "uod:it_offer")
    sid = data["session_id"]
    vertex, edges = _line_and_edges(data)

    preview = client.post(
        f"/ergasterion/sessions/{sid}/closure",
        json={"selected_elements": [vertex], "rule": "IT+"},
    ).json()["data"]
    assert preview["iterated_as_named"] is True and preview["refused_as_named"] is False
    assert preview["closed_subgraph"] == [vertex]
    assert preview["proposed_selection"] == sorted([vertex] + edges)

    session = isolated_tomos["session_manager"].get_session(sid)
    applied = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "IT+", "parameters": {
            "selected_elements": [vertex],
            "target_area": session.current_egi.sheet}},
    ).json()
    assert applied["success"] is True, applied.get("error")
    session = isolated_tomos["session_manager"].get_session(sid)
    assert same_graph(session.current_egi, parse_egif("(P *x) (Q x) *y"))


def test_it_plus_of_the_offered_closure_copies_the_closed_subgraph(
        client, isolated_tomos):
    from egif_parser_dau import parse_egif
    from dau_kernel import same_graph

    _seed_egif_uod(isolated_tomos, "(P *x) (Q x)", "it_offer_2")
    data = _open_session(client, "uod:it_offer_2")
    sid = data["session_id"]
    vertex, edges = _line_and_edges(data)
    session = isolated_tomos["session_manager"].get_session(sid)
    applied = client.post(
        f"/ergasterion/sessions/{sid}/apply",
        json={"rule": "IT+", "parameters": {
            "selected_elements": [vertex] + edges,
            "target_area": session.current_egi.sheet}},
    ).json()
    assert applied["success"] is True, applied.get("error")
    session = isolated_tomos["session_manager"].get_session(sid)
    assert same_graph(session.current_egi, parse_egif("(P *x) (Q x) (P *y) (Q y)"))


def test_the_closure_preview_offers_nothing_when_an_edge_is_named(
        client, isolated_tomos):
    """An edge brings its vertices into the copy whether or not they are
    named (Def 12.10: the subgraph an edge generates), so naming the edge of
    ``(P *x)`` leaves nothing to offer."""
    _seed_egif_uod(isolated_tomos, "(P *x)", "it_offer_3")
    data = _open_session(client, "uod:it_offer_3")
    _vertex, edges = _line_and_edges(data)
    preview = client.post(
        f"/ergasterion/sessions/{data['session_id']}/closure",
        json={"selected_elements": edges, "rule": "IT+"},
    ).json()["data"]
    assert preview["iterated_as_named"] is True
    assert preview["proposed_selection"] is None


# --------------------------------------------------------------------------- #
# DC+ goes where its subject is (Phase 3 item 5)                              #
# --------------------------------------------------------------------------- #


def _unchanged(isolated_tomos, sid, egi) -> bool:
    from eg_navigation import same_graph
    return same_graph(isolated_tomos["session_manager"].get_session(sid).current_egi, egi)


def _dc_session(client, isolated_tomos, uod_id):
    _seed_egif_uod(isolated_tomos, '(P "a") ~[ (Q "b") ]', uod_id)
    data = _open_session(client, f"uod:{uod_id}")
    sid = data["session_id"]
    egi = isolated_tomos["session_manager"].get_session(sid).current_egi
    cut = next(c.id for c in egi.Cut)
    p = next(e for e in egi.nu if egi.rel[e] == "P")
    q = next(e for e in egi.nu if egi.rel[e] == "Q")
    return sid, egi, cut, p, q


def _dc(client, sid, **parameters):
    return client.post(f"/ergasterion/sessions/{sid}/apply",
                       json={"rule": "DC+", "parameters": parameters}).json()


def test_dc_plus_with_a_spot_that_is_not_the_subject_s_area_is_refused(
        client, isolated_tomos):
    """Dau Def 15.2 (p.162, 164): the double cut goes in the context whose contents
    it encloses. Until 2026-11-27 the workshop ignored the spot, applied the
    move in the subject's own area and recorded the spot it had ignored."""
    sid, egi, cut, p, _q = _dc_session(client, isolated_tomos, "dc_spot_1")
    refused = _dc(client, sid, selected_elements=[p], target_area=cut)
    assert refused["success"] is False
    assert refused["error"]["code"] == "RULE_PRECONDITION_FAILED"
    assert refused["error"]["step_id"] == "select_area"
    assert "Def 15.2" in refused["error"]["message"]
    assert _unchanged(isolated_tomos, sid, egi)

    check = client.post(f"/ergasterion/sessions/{sid}/rule-check", json={
        "parameters": {"selected_elements": [p], "target_area": cut}}).json()
    verdict = next(v for v in check["data"]["verdicts"] if v["rule"] == "DC+")
    assert verdict["legal"] is False and verdict["step_id"] == "select_area"

    applied = _dc(client, sid, selected_elements=[p], target_area=egi.sheet)
    assert applied["success"] is True, applied.get("error")


@pytest.mark.parametrize("subject", ["two areas", "unknown element"])
def test_dc_plus_with_an_invalid_subject_is_refused_and_nothing_else_is_done(
        client, isolated_tomos, subject):
    """Until 2026-11-27 the workshop dropped a subject it had found invalid
    and wrapped the whole sheet instead."""
    sid, egi, _cut, p, q = _dc_session(client, isolated_tomos, "dc_spot_2")
    chosen = [p, q] if subject == "two areas" else ["no-such-element"]
    refused = _dc(client, sid, selected_elements=chosen)
    assert refused["success"] is False
    assert refused["error"]["code"] == "RULE_PRECONDITION_FAILED"
    assert refused["error"]["step_id"] == "select"
    assert _unchanged(isolated_tomos, sid, egi)

    check = client.post(f"/ergasterion/sessions/{sid}/rule-check", json={
        "parameters": {"selected_elements": chosen}}).json()
    verdict = next(v for v in check["data"]["verdicts"] if v["rule"] == "DC+")
    assert verdict["legal"] is False


def test_dc_plus_with_no_argument_records_what_it_enclosed(client, isolated_tomos):
    """R4: the whole-sheet default is kept, and the recorded step names the
    selection it enclosed. A step that names its subject records only that."""
    sid, egi, _cut, p, _q = _dc_session(client, isolated_tomos, "dc_spot_3")
    applied = _dc(client, sid, selected_elements=[])
    assert applied["success"] is True, applied.get("error")
    session = isolated_tomos["session_manager"].get_session(sid)
    step = session.chain.steps[-1]
    assert step.parameters["enclosed_elements"] == sorted(egi.area[egi.sheet])

    sid2, _egi2, _cut2, p2, _q2 = _dc_session(client, isolated_tomos, "dc_spot_4")
    assert _dc(client, sid2, selected_elements=[p2])["success"] is True
    step2 = isolated_tomos["session_manager"].get_session(sid2).chain.steps[-1]
    assert "enclosed_elements" not in step2.parameters


# -- a cut names everything in it (Phase 3 item 6) ----------------------------

@pytest.mark.parametrize("rule", ["ERA", "DC+"])
def test_a_cut_named_with_its_contents_is_taken_as_the_cut(client, isolated_tomos, rule):
    """Until 2026-11-27 the workshop refused the selection ("All selected
    elements must be in the same area"). A cut named with some of its contents
    names the cut (Dau Def 12.10, p.132), and the move is the one the cut
    alone gets."""
    from eg_navigation import same_graph

    results = []
    for n, with_contents in enumerate((False, True)):
        sid, egi, cut, _p, q = _dc_session(client, isolated_tomos, f"cut_named_{rule[:2]}_{n}")
        selection = [cut, q] if with_contents else [cut]
        check = client.post(f"/ergasterion/sessions/{sid}/rule-check", json={
            "parameters": {"selected_elements": selection}}).json()
        verdict = next(v for v in check["data"]["verdicts"] if v["rule"] == rule)
        assert verdict["legal"] is True, verdict
        applied = client.post(f"/ergasterion/sessions/{sid}/apply", json={
            "rule": rule, "parameters": {"selected_elements": selection}}).json()
        assert applied["success"] is True, applied.get("error")
        results.append(isolated_tomos["session_manager"].get_session(sid).current_egi)
    assert same_graph(*results)
    assert len(results[0].Cut) == (0 if rule == "ERA" else 3)


# -- IT- finds an original in the candidate's own context (Phase 3 item 7) ----

def test_a_copy_beside_its_original_is_deiterated_and_the_original_shown(
        client, isolated_tomos):
    """Until 2026-11-27 the workshop refused to deiterate a copy standing
    beside its original ("No enclosing areas found"). Iteration copies into
    the subgraph's own context too (Dau Def 15.2, p.162, 164). The original
    the workshop highlights is the twin, never the candidate itself."""
    _seed_egif_uod(isolated_tomos, '(P "a") ~[ (Rain) ] ~[ (Rain) ]', "it_minus_beside")
    sid = _open_session(client, "uod:it_minus_beside")["session_id"]
    egi = isolated_tomos["session_manager"].get_session(sid).current_egi
    cut, twin = sorted(c.id for c in egi.Cut)

    shown = client.post(f"/ergasterion/sessions/{sid}/deiteration-original",
                        json={"selected_elements": [cut]}).json()["data"]
    assert shown["valid"] is True and shown["found"] is True
    assert set(shown["original_elements"]) == {twin} | set(egi.area[twin])

    applied = client.post(f"/ergasterion/sessions/{sid}/apply", json={
        "rule": "IT-", "parameters": {"selected_elements": [cut]}}).json()
    assert applied["success"] is True, applied.get("error")
    after = isolated_tomos["session_manager"].get_session(sid).current_egi
    assert {c.id for c in after.Cut} == {twin}


def test_it_minus_of_a_line_without_its_edge_is_refused_and_the_closure_offered(
        client, isolated_tomos):
    """IT- takes its candidate as named, as ERA does (R3). Until 2026-11-27
    the workshop deiterated the closure of a line named alone — the line and
    its edge, where only the line was named."""
    _seed_egif_uod(isolated_tomos, "(P *x) (P *y)", "it_minus_offer")
    sid = _open_session(client, "uod:it_minus_offer")["session_id"]
    egi = isolated_tomos["session_manager"].get_session(sid).current_egi
    vertex = sorted(v.id for v in egi.V)[0]
    edge = next(e for e, vs in egi.nu.items() if vertex in vs)

    preview = client.post(f"/ergasterion/sessions/{sid}/closure", json={
        "selected_elements": [vertex], "rule": "IT-"}).json()["data"]
    assert preview["refused_as_named"] is True
    assert preview["proposed_selection"] == sorted([vertex, edge])

    refused = client.post(f"/ergasterion/sessions/{sid}/apply", json={
        "rule": "IT-", "parameters": {"selected_elements": [vertex]}}).json()
    assert refused["success"] is False
    assert refused["error"]["code"] == "RULE_PRECONDITION_FAILED"
    assert refused["error"]["proposed_selection"] == preview["proposed_selection"]
    assert _unchanged(isolated_tomos, sid, egi)

    applied = client.post(f"/ergasterion/sessions/{sid}/apply", json={
        "rule": "IT-",
        "parameters": {"selected_elements": preview["proposed_selection"]}}).json()
    assert applied["success"] is True, applied.get("error")
    after = isolated_tomos["session_manager"].get_session(sid).current_egi
    assert len(after.V) == 1 and len(after.nu) == 1


# -- the door enforces (Phase 4 of the conformance arc, 2026-11-28) ----------

def _kernel_rejects(monkeypatch):
    import dau_kernel
    monkeypatch.setattr(dau_kernel, "check_step", lambda *_a, **_k: dau_kernel.StepCheck(
        dau_kernel.REJECTED, "the result differs from the licensed change (this test's)"))


def test_a_step_the_kernel_rejects_is_refused_by_name_and_nothing_is_recorded(
        client, isolated_tomos, monkeypatch):
    """The workshop's apply goes through the door, and the door raises when
    the kernel rejects the engine's result. The route answers
    ``CALCULUS_VIOLATION`` and the session holds what it held."""
    sid, egi, _cut, p, _q = _dc_session(client, isolated_tomos, "enforce_1")
    steps_before = len(isolated_tomos["session_manager"].get_session(sid).chain.steps)
    _kernel_rejects(monkeypatch)
    refused = _dc(client, sid, selected_elements=[p], target_area=egi.sheet)
    assert refused["success"] is False
    assert refused["error"]["code"] == "CALCULUS_VIOLATION"
    assert "differs from the licensed change" in refused["error"]["message"]
    assert _unchanged(isolated_tomos, sid, egi)
    assert len(isolated_tomos["session_manager"].get_session(sid).chain.steps) == steps_before


def test_the_dry_run_reports_a_rejected_step_and_never_raises(
        client, isolated_tomos, monkeypatch):
    """A dry run changes nothing, so the door does not raise for it; the rule
    check still answers for every rule."""
    sid, egi, _cut, p, _q = _dc_session(client, isolated_tomos, "enforce_2")
    _kernel_rejects(monkeypatch)
    check = client.post(f"/ergasterion/sessions/{sid}/rule-check", json={
        "parameters": {"selected_elements": [p], "target_area": egi.sheet}}).json()
    assert check["success"] is True
    verdict = next(v for v in check["data"]["verdicts"] if v["rule"] == "DC+")
    assert verdict["legal"] is True          # the protocol's answer; had the door raised, False
    assert _unchanged(isolated_tomos, sid, egi)


def test_a_workshop_step_keeps_its_certificate_through_a_draft(client, isolated_scratch):
    """The move the kernel was asked about is recorded with the step, written
    with the draft and read back with it. The fixing of the graph is a
    composition step and carries none."""
    data = _open_fixed(client, "empty_sheet")
    sid = data["session_id"]
    assert _apply(client, sid, "DC+")["success"] is True
    manager = ergasterion_route.get_ergasterion_session_manager()
    fixed, dc = manager.get_session(sid).chain.steps
    assert fixed.certificate is None
    assert [s["rule"] for s in dc.certificate["steps"]] == ["DC+"]
    assert dc.certificate["status"] == "accepted" and dc.rule_version == RULE_VERSION

    scid = client.post(f"/ergasterion/sessions/{sid}/save-to-scratch",
                       json={"name": "kept"}).json()["data"]["scratch_id"]
    chain, _meta, _deltas = isolated_scratch.load(scid)
    assert chain.steps[1].certificate == dc.certificate and chain.steps[1].rule_version == RULE_VERSION


def test_a_draft_whose_stored_certificate_fails_is_not_opened(client, isolated_scratch):
    import json as _json

    data = _open_fixed(client, "empty_sheet")
    sid = data["session_id"]
    _apply(client, sid, "DC+")
    scid = client.post(f"/ergasterion/sessions/{sid}/save-to-scratch",
                       json={"name": "altered"}).json()["data"]["scratch_id"]
    path = isolated_scratch.root / scid / "chain.jsonl"
    lines = path.read_text().splitlines()
    record = _json.loads(lines[-1])
    record["certificate"]["steps"][0]["rule"] = "ERA"
    lines[-1] = _json.dumps(record)
    path.write_text("\n".join(lines) + "\n")

    refused = client.post(f"/ergasterion/scratch/{scid}/open").json()
    assert refused["success"] is False
    assert refused["error"]["code"] == "CERTIFICATE_REJECTED"
    assert "DC+" in refused["error"]["message"]
