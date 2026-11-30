"""
Tests for the Agon (arena) web routes — the Endoporeutic Game as a route.

Agon is the *contest* mode in the Organon / Ergasterion / Agon trio.
Unlike Ergasterion's solo chain, an Agon session records a **dialogical
episode**: a contest between the Graphist (proposal G) and the Grapheus
(model M), with the **Agonothetes** assigning meaning afterward via an
*open* choice from the outcome taxonomy (deduction / induction /
abduction; assert / revise / fork / conjecture / reject).  See
``docs/ENDOPOREUTIC_GAME_GUIDE.md`` and Pietarinen 2006.

V1 is a thin, flexible slice (CURRENT_PLAN.md): hot-seat (one user drives
both roles), open disposition, nothing auto-asserts.  This file pins the
contract:

1. **Start** — raw initial_egif; M/G frame ``~[ M ~[ G ] ]``; invalid setup
   refused; the payload carries Task-1 introspection + legal_areas + role.
2. **Move** — a legal move advances the dialogical episode and flips the
   player; an out-of-territory move is refused with the engine's message;
   a move with no target_area is refused.
3. **Concede** — ends the contest and surfaces the disposition taxonomy.
4. **Disposition (open)** — a non-asserting choice records a judgment with
   no corpus write; an asserting choice without a target id is refused;
   an asserting choice persists the contest as a corpus record whose
   chain ``load_chain`` round-trips; §3.3 refusal at that boundary aborts
   cleanly with nothing on disk.
5. **Lifecycle/refs** — unknown game id refused; HTML served; taxonomy
   listed.
"""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

import tomos_service
from layout_dto import LayoutDTO
from tomos_service import TomosService
from web_api import main as web_main
from web_api.routes import agon as agon_route
from web_api.services.agon_session_manager import AgonSessionManager
from certificate_record import RULE_VERSION


TOMOS_ROOT = Path(__file__).parent.parent / "tomos"

# A simple beta frame: "every human is mortal", goal "Mortal".
FRAME = "~[ (Human *x) ~[ (Mortal x) ] ]"
GOAL = "(Mortal *y)"


@pytest.fixture
def client():
    return TestClient(web_main.app)


@pytest.fixture
def fresh_agon(monkeypatch):
    """Reset the Agon session-manager singleton so tests are independent."""
    manager = AgonSessionManager()
    monkeypatch.setattr(agon_route, "get_agon_session_manager", lambda: manager)
    return manager


@pytest.fixture
def isolated_tomos(tmp_path, monkeypatch):
    """Point the Agon route's TomosService at a tmp dir, seeded with one UoD."""
    tmp_tomos = tmp_path / "tomos"
    tmp_tomos.mkdir(parents=True)
    fresh = TomosService(tmp_tomos)

    real = TomosService(TOMOS_ROOT)
    uod_ids = [u["uod_id"] for u in real.list_uods()]
    seed_candidates = ["alpha_man_mortal", "peirce_modus_ponens"]
    seed_id = next((c for c in seed_candidates if c in uod_ids), uod_ids[0])
    fresh.save_uod(real.load_uod(seed_id))

    monkeypatch.setattr(agon_route, "_tomos_service", fresh)
    return {"service": fresh, "seed_id": seed_id, "tomos_root": tmp_tomos}


# --------------------------------------------------------------------------- #
# Helpers                                                                      #
# --------------------------------------------------------------------------- #


def _start(client, **payload):
    body = client.post("/agon/games", json=payload).json()
    return body


def _sheet_id(data):
    areas = data["introspection"]["areas"]
    return next(a for a, rec in areas.items() if rec["is_sheet"])


def _play_one_peel_ins(client, data, insert_egif='~[ ~[ (Mortal *m) ] ]'):
    """Open with the EPG's own move, not a constructive filler.

    This used to play DC+ on the sheet, described in the test as a "neutral
    move". DC+ builds, and the EPG does not build: its repertoire is IT-, INS
    of a negation around a negation, and DC-. The opening here is the first
    half of a peel — a doubly-negated copy scribed beside an enclosure, which
    is licensed because the whole game is scribed in a negative context.
    """
    gid = data["game_id"]
    area = _graphist_area(data)
    return client.post(
        f"/agon/games/{gid}/move",
        json={"rule": "INS", "parameters": {
            "selected_elements": [], "target_area": area, "egif_content": insert_egif}},
    ).json()


def _graphist_area(data):
    """The frame-level area the Graphist owns at the start of play."""
    areas = data.get("legal_areas") or []
    assert areas, "no legal areas for the current player"
    first = areas[0]
    return first["area_id"] if isinstance(first, dict) else first[0]


# --------------------------------------------------------------------------- #
# 1. Start                                                                     #
# --------------------------------------------------------------------------- #


def test_start_raw_initial_carries_introspection_and_role(client, fresh_agon):
    body = _start(client, initial_egif=FRAME, goal_egif=GOAL, first_player="Proposer")
    assert body["success"] is True, body.get("error")
    d = body["data"]
    assert d["game_id"]
    assert d["current_player"] == "Proposer"
    assert d["current_role"] == "Graphist"
    assert d["outcome"] == "ongoing"
    assert d["is_over"] is False
    # Task-1 introspection present, with a negative cut interior.
    assert "areas" in d["introspection"] and "elements" in d["introspection"]
    assert any(rec["polarity"] == "negative" for rec in d["introspection"]["areas"].values())
    # Graphist territory = negative areas; legal_areas should be non-empty.
    assert isinstance(d["legal_areas"], list)
    assert d["episode"]["moves"] == []


def test_start_model_proposal_builds_frame(client, fresh_agon):
    body = _start(
        client,
        model_egif="(Human *x) ~[ (Human x) ~[ (Mortal x) ] ]",
        proposal_egif="(Mortal *y)",
    )
    assert body["success"] is True, body.get("error")
    framed = body["data"]["episode"]["setup"]["framed_egif"]
    assert framed.startswith("~[") and framed.rstrip().endswith("]")
    # The proposal is nested one cut deeper than the model.
    assert "(Mortal" in framed


def test_start_invalid_setup_refused(client, fresh_agon):
    body = _start(client, first_player="Proposer")  # no graph at all
    assert body["success"] is False
    assert body["error"]["code"] == "INVALID_SETUP"


def test_start_from_corpus_uod_as_model(client, fresh_agon, isolated_tomos):
    body = _start(
        client,
        base_source=f"uod:{isolated_tomos['seed_id']}",
        proposal_egif="(Mortal *y)",
    )
    assert body["success"] is True, body.get("error")
    assert body["data"]["episode"]["setup"]["base_source"].startswith("uod:")


# --------------------------------------------------------------------------- #
# 2. Move                                                                      #
# --------------------------------------------------------------------------- #


def test_move_advances_episode_and_flips_player(client, fresh_agon):
    d = _start(client, initial_egif=FRAME, goal_egif=GOAL)["data"]
    assert d["current_role"] == "Graphist"
    body = _play_one_peel_ins(client, d)
    assert body["success"] is True, body.get("error")
    nd = body["data"]
    assert len(nd["episode"]["moves"]) == 1
    move = nd["episode"]["moves"][0]
    assert move["rule"] == "INS"
    assert move["role"] == "Graphist"          # the player who moved
    assert nd["current_role"] == "Grapheus"    # turn flipped


def test_move_out_of_territory_refused(client, fresh_agon):
    """After the Graphist's opening peel, the Grapheus cannot act at the Graphist's level."""
    d = _start(client, initial_egif=FRAME, goal_egif=GOAL)["data"]
    after = _play_one_peel_ins(client, d)["data"]
    assert after["current_role"] == "Grapheus"
    body = client.post(
        f"/agon/games/{after['game_id']}/move",
        json={"rule": "INS", "parameters": {"target_area": _sheet_id(after), "egif_content": "(Z *q)"}},
    ).json()
    assert body["success"] is False
    assert body["error"]["code"] == "ILLEGAL_MOVE"


def test_move_without_target_area_refused(client, fresh_agon):
    d = _start(client, initial_egif=FRAME, goal_egif=GOAL)["data"]
    body = client.post(
        f"/agon/games/{d['game_id']}/move",
        json={"rule": "DC+", "parameters": {"selected_elements": []}},
    ).json()
    assert body["success"] is False
    assert body["error"]["code"] == "MISSING_TARGET_AREA"


# --------------------------------------------------------------------------- #
# 3. Concede → dispositions surface                                            #
# --------------------------------------------------------------------------- #


def test_concede_ends_game_and_surfaces_dispositions(client, fresh_agon):
    d = _start(client, initial_egif=FRAME, goal_egif=GOAL)["data"]
    body = client.post(f"/agon/games/{d['game_id']}/concede").json()
    assert body["success"] is True
    nd = body["data"]
    assert nd["is_over"] is True
    assert nd["winner"] == "Skeptic"  # Graphist (first to move) conceded
    assert "available_dispositions" in nd
    keys = {x["key"] for x in nd["available_dispositions"]}
    assert {"theorem_registration", "abductive_hypothesis", "open_conjecture"} <= keys


# --------------------------------------------------------------------------- #
# 4. Disposition (open Agonothetes choice)                                     #
# --------------------------------------------------------------------------- #


def test_non_asserting_disposition_records_without_corpus_write(client, fresh_agon):
    d = _start(client, initial_egif=FRAME, goal_egif=GOAL)["data"]
    gid = d["game_id"]
    client.post(f"/agon/games/{gid}/concede")
    body = client.post(
        f"/agon/games/{gid}/disposition",
        json={"disposition": "open_conjecture", "notes": "interesting"},
    ).json()
    assert body["success"] is True
    assert body["data"]["asserted"] is False
    assert body["data"]["disposition"]["key"] == "open_conjecture"


def test_asserting_disposition_requires_target(client, fresh_agon):
    d = _start(client, initial_egif=FRAME, goal_egif=GOAL)["data"]
    gid = d["game_id"]
    client.post(f"/agon/games/{gid}/concede")
    body = client.post(
        f"/agon/games/{gid}/disposition",
        json={"disposition": "theorem_registration"},
    ).json()
    assert body["success"] is False
    assert body["error"]["code"] == "DISPOSITION_ERROR"


def test_asserting_disposition_persists_contest_chain(client, fresh_agon, isolated_tomos):
    """An asserting disposition writes a corpus record whose chain round-trips."""
    d = _start(client, initial_egif=FRAME, goal_egif=GOAL)["data"]
    gid = d["game_id"]
    # Play one move so the episode → chain has a step.
    moved = _play_one_peel_ins(client, d)
    assert moved["success"] is True, moved.get("error")
    client.post(f"/agon/games/{gid}/concede")

    target = "agon-contest-v1"
    body = client.post(
        f"/agon/games/{gid}/disposition",
        json={"disposition": "theorem_registration", "target_uod_id": target,
              "name": "Contest result"},
    ).json()
    assert body["success"] is True, body.get("error")
    assert body["data"]["asserted"] is True
    assert body["data"]["asserted_uod_id"] == target
    assert body["data"]["step_count"] == 1
    # The disposition surfaces the standing the asserted graph now carries — a
    # transformation-game episode is a sound chain, so ⛓ derived, with the
    # "correspondence, not truth" non-claim for the Agon UI to show.
    standing = body["data"]["standing"]
    assert standing["key"] == "derived" and standing["glyph"] == "⛓"
    assert "not truth" in standing["non_claim"]

    svc = isolated_tomos["service"]
    assert svc.uod_exists(target)
    chain = svc.load_chain(target)
    assert chain is not None
    assert len(chain.steps) == 1
    # The dialogical role is recorded in the step.
    assert "(Graphist)" in chain.steps[0].rule_name
    # And, since 2026-11-28, the move as the kernel was asked about it: the
    # contest's step carries its certificate into the corpus record, and what
    # vouches for the step is that certificate, checked again on reading.
    from certificate_record import CERTIFIED, chain_report
    step = chain.steps[0]
    assert step.rule_version == RULE_VERSION
    assert [s["rule"] for s in step.certificate["steps"]] == ["INS"]
    assert step.certificate["status"] == "accepted"
    assert [r.standing for r in chain_report(chain)] == [CERTIFIED]


def test_a_deiteration_along_a_line_is_one_move_recorded_with_its_steps(
    client, fresh_agon, isolated_tomos
):
    """The author's ruling of 2026-11-30 (R25). "Socrates is human" put to a
    model that says so is ink on the model's own line of identity — not what
    one deiteration of Dau's erases (Def 15.2, p.164). The contest takes it as
    one IT- of the game: one move in the episode, recorded as the derived rule
    with the steps it amounts to, and its certificate — every step, with the
    graphs between — goes into the chain the contest saves."""
    from certificate_record import CERTIFIED, chain_report
    from dau_kernel import same_graph
    from egif_parser_dau import parse_egif

    body = _start(client, model_egif='(Human "socrates")',
                  proposal_egif='(Human "socrates")', first_player="Skeptic")
    assert body["success"] is True, body.get("error")
    gid = body["data"]["game_id"]
    egi = fresh_agon.get_game(gid).state.current_egi
    frame = next(c.id for c in egi.Cut if egi.get_context(c.id) == egi.sheet)
    inner = next(c.id for c in egi.Cut if egi.get_context(c.id) == frame)
    piece = next(e for e in egi.area[inner] if e in egi.nu)

    moved = client.post(
        f"/agon/games/{gid}/move",
        json={"rule": "IT-", "parameters": {
            "selected_elements": [piece], "target_area": inner}},
    ).json()
    assert moved["success"] is True, moved.get("error")

    moves = moved["data"]["episode"]["moves"]
    assert len(moves) == 1                       # one move, whatever its steps
    move = moves[0]
    assert move["rule"] == "DEITERATE_JOINED" and move["role"] == "Grapheus"
    derivation = move["parameters"]["derivation"]
    assert len(derivation) > 1 and "IT-" in derivation
    assert move["parameters"]["derived"] is True
    assert move["parameters"]["asked_as"] == "IT-"
    assert same_graph(parse_egif(move["resulting_egif"]),
                      parse_egif('~[ (Human "socrates") ~[ ] ]'))
    assert moved["data"]["current_role"] == "Graphist"   # the turn passed once

    client.post(f"/agon/games/{gid}/concede")
    target = "agon-contest-along-the-line"
    body = client.post(
        f"/agon/games/{gid}/disposition",
        json={"disposition": "theorem_registration", "target_uod_id": target,
              "name": "Along the line"},
    ).json()
    assert body["success"] is True, body.get("error")

    chain = isolated_tomos["service"].load_chain(target)   # re-checks on reading
    assert len(chain.steps) == 1
    step = chain.steps[0]
    assert step.rule_name == "DEITERATE_JOINED (Grapheus)"
    assert step.parameters["derivation"] == derivation
    assert [s["rule"] for s in step.certificate["steps"]] == derivation
    assert step.certificate["status"] == "accepted"
    assert [r.standing for r in chain_report(chain)] == [CERTIFIED]


def test_the_payload_names_the_rules_the_player_to_move_may_play(client, fresh_agon):
    """The page's rule buttons follow the game, not a list of their own. Both
    players play IT-, INS and DC- since 2026-09-07; until 2026-11-30 the page
    still gave the Graphist "INS · IT+ · DC+" and the Grapheus "ERA · IT- ·
    DC-" and disabled the rest, so the Graphist could not press IT- at all."""
    from endoporeutic_game import EndoporeuticGame, Player

    engine = EndoporeuticGame()
    d = _start(client, initial_egif=FRAME, first_player="Proposer")["data"]
    assert d["current_role"] == "Graphist"
    assert d["rules"] == engine.rules_for(Player.PROPOSER) == ["DC-", "INS", "IT-"]

    moved = _play_one_peel_ins(client, d)
    assert moved["success"] is True, moved.get("error")
    assert moved["data"]["current_role"] == "Grapheus"
    assert moved["data"]["rules"] == engine.rules_for(Player.SKEPTIC) == ["DC-", "INS", "IT-"]

    # What the payload leaves out the engine refuses, whoever asks.
    gid, area = d["game_id"], _graphist_area(moved["data"])
    for rule in ("DC+", "IT+", "ERA"):
        refused = client.post(
            f"/agon/games/{gid}/move",
            json={"rule": rule, "parameters": {"selected_elements": [], "target_area": area}},
        ).json()
        assert refused["success"] is False
        assert refused["error"]["code"] == "ILLEGAL_MOVE"


def test_the_page_takes_its_rule_buttons_from_the_game():
    """No role's rules are written into the page: it reads ``rules`` from the
    payload, so the buttons cannot fall behind the engine again."""
    page = (Path(agon_route.__file__).parents[2] / "web_viewer" / "agon.html").read_text()
    assert "d.rules" in page
    for stale in ("INS · IT+ · DC+", "ERA · IT- · DC-",
                  "['INS','IT+','DC+']", "['ERA','IT-','DC-']"):
        assert stale not in page, stale


def test_asserting_disposition_refuses_drifted_drawing_cleanly(
    client, fresh_agon, isolated_tomos, monkeypatch
):
    """§3.3 failure at the asserting boundary aborts with nothing on disk."""
    d = _start(client, initial_egif=FRAME, goal_egif=GOAL)["data"]
    gid = d["game_id"]
    _play_one_peel_ins(client, d)
    client.post(f"/agon/games/{gid}/concede")

    from elk_layout_engine import ELKLayoutEngine

    class _BrokenEngine:
        def generate_layout(self, egi, style, layout_deltas=None):
            real = ELKLayoutEngine().generate_layout(egi, style, layout_deltas)
            if not real.vertex_positions:
                return real
            victim = next(iter(real.vertex_positions))
            return LayoutDTO(
                vertex_positions={k: v for k, v in real.vertex_positions.items() if k != victim},
                predicate_positions=dict(real.predicate_positions),
                cut_bounds=dict(real.cut_bounds),
                ligature_paths=list(real.ligature_paths),
                area_hierarchy={k: set(v) for k, v in real.area_hierarchy.items()},
                viewport_bounds=real.viewport_bounds,
                sheet_id=real.sheet_id,
                style=real.style,
            )

    monkeypatch.setattr(tomos_service, "ELKLayoutEngine", lambda: _BrokenEngine())

    target = "should-not-persist"
    body = client.post(
        f"/agon/games/{gid}/disposition",
        json={"disposition": "theorem_registration", "target_uod_id": target},
    ).json()
    assert body["success"] is False
    assert body["error"]["code"] == "CORRESPONDENCE_VIOLATION"

    uod_dir = isolated_tomos["tomos_root"] / "universes" / target
    assert not uod_dir.exists() or not any(uod_dir.iterdir())
    assert not isolated_tomos["service"].uod_exists(target)


# --------------------------------------------------------------------------- #
# 5. Lifecycle / references                                                    #
# --------------------------------------------------------------------------- #


def test_unknown_game_refused(client, fresh_agon):
    body = client.get("/agon/games/nope").json()
    assert body["success"] is False
    assert body["error"]["code"] == "GAME_NOT_FOUND"


def test_dispositions_taxonomy_listed(client):
    body = client.get("/agon/dispositions").json()
    assert body["success"] is True
    keys = {d["key"] for d in body["data"]}
    # The three modes of inference are represented.
    modes = {d["mode"] for d in body["data"]}
    assert {"deduction", "induction", "abduction"} <= modes
    assert "theorem_registration" in keys


def test_html_served(client):
    resp = client.get("/agon")
    assert resp.status_code == 200
    assert "Agon" in resp.text
