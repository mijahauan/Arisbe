"""The workshop's Iterate and Deiterate, as Peirce draws them (R23 and R24).

Dau's one iteration copies every vertex of its subgraph (Def 15.2, p.164), so the
copy of ``(P x)`` stands on a line of its own; and a subgraph holds the vertices
of its edges (Def 12.10, p.132), so ink hooked onto a line it does not hold is no
copy one deiteration erases. Peirce's move — the copy drawn on the same line of
identity (4.506; Dau §14.2) — is several of Dau's steps, and Arisbe has them as
the derived rules ITERATE_AND_JOIN and DEITERATE_JOINED.

Until 2026-11-30 the workshop offered neither: its IT+ gave the separate copy
and its IT− refused, naming a rule no button performed. The author ruled that
day ("Yes to both"):

* **R23** — "Iterate" means Peirce's form by default, Dau's separate copy the
  named alternative. Built as: a line the selection names is copied; a line it
  does not name stays shared.
* **R24** — the deiteration is performed under the same button, its label
  saying what will be recorded.

One move to the user; Dau's steps in the record, each certified. These tests go
through the workshop's routes and read the graph and the stored step, never the
success flag alone.
"""
import pytest

import certificate_record
import dau_kernel
from certificate_record import RULE_VERSION
from dau_kernel import same_graph
from egif_parser_dau import parse_egif
from proof_authoring import replay_step

from test_ergasterion_routes import (  # noqa: F401  (fixtures and helpers)
    client, isolated_tomos, _seed_egif_uod, _open_session,
)


# --------------------------------------------------------------------------- #
# helpers                                                                     #
# --------------------------------------------------------------------------- #


def _open(client, tomos, egif, uod_id):
    _seed_egif_uod(tomos, egif, uod_id)
    sid = _open_session(client, f"uod:{uod_id}")["session_id"]
    return sid, _egi(tomos, sid)


def _session(tomos, sid):
    return tomos["session_manager"].get_session(sid)


def _egi(tomos, sid):
    return _session(tomos, sid).current_egi


def _depth(egi, area):
    depth = 0
    while area != egi.sheet:
        area = egi.get_context(area)
        depth += 1
    return depth


def _edge(egi, relation, depth):
    """The one edge named ``relation`` standing ``depth`` cuts down."""
    found = [e.id for e in egi.E
             if egi.rel[e.id] == relation and _depth(egi, egi.get_context(e.id)) == depth]
    assert len(found) == 1, (relation, depth, found)
    return found[0]


def _cut(egi, depth):
    found = [c.id for c in egi.Cut if _depth(egi, c.id) == depth]
    assert len(found) == 1, (depth, found)
    return found[0]


def _apply(client, sid, rule, **parameters):
    return client.post(f"/ergasterion/sessions/{sid}/apply",
                       json={"rule": rule, "parameters": parameters}).json()


def _check(client, sid, rule, **parameters):
    body = client.post(f"/ergasterion/sessions/{sid}/rule-check",
                       json={"rules": [rule], "parameters": parameters}).json()
    assert body["success"] is True, body.get("error")
    (verdict,) = body["data"]["verdicts"]
    return verdict


def _last_step(tomos, sid):
    chain = _session(tomos, sid).chain
    step = chain.steps[-1]
    return step, chain.states[step.from_state_id], chain.states[step.to_state_id]


def _vouched(step, source, result):
    """The stored certificate, re-checked by the kernel on the stored graphs."""
    assert step.rule_version == RULE_VERSION
    assert step.certificate is not None, "the step stores no certificate"
    status, why = certificate_record.recheck(step.certificate, source, result)
    assert status == dau_kernel.ACCEPTED, (status, why)
    return [move["rule"] for move in step.certificate["steps"]]


# --------------------------------------------------------------------------- #
# R24 — deiteration along the line                                             #
# --------------------------------------------------------------------------- #


def test_ink_on_a_shared_line_is_deiterated_and_recorded_as_the_derived_rule(
        client, isolated_tomos):
    """``*x (P x) ~[ (P x) ]``: the inner atom hooks the line its original
    stands on. One button, one move; the record holds Dau's five steps."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (P x) ]", "g_line")
    inner = _edge(egi, "P", 1)

    applied = _apply(client, sid, "IT-", selected_elements=[inner])
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid), parse_egif("*x (P x) ~[ ]"))

    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "DEITERATE_JOINED"
    steps = ["SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"]
    assert step.parameters["derivation"] == steps
    assert _vouched(step, source, result) == steps
    # what the client sent is kept beside what a replay needs
    assert step.parameters["selected_elements"] == [inner]
    assert same_graph(replay_step(source, step.parameters), result)


def test_a_named_atom_against_its_twin_is_deiterated_the_same_way(client, isolated_tomos):
    """``(P "a") ~[ (P "a") ]`` parses to one vertex named a carrying both
    edges (one constant, one line), so the inner atom is the same shape."""
    sid, egi = _open(client, isolated_tomos, '(P "a") ~[ (P "a") ]', "g_name")
    applied = _apply(client, sid, "IT-", selected_elements=[_edge(egi, "P", 1)])
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid), parse_egif('(P "a") ~[ ]'))
    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "DEITERATE_JOINED"
    assert "IT-" in _vouched(step, source, result)


def test_ink_on_a_line_from_further_out_is_deiterated_too(client, isolated_tomos):
    """R21's case: copy and original both hook a line standing outside the
    original's context. A vertex is added to the ligature first."""
    sid, egi = _open(client, isolated_tomos, "*x ~[ (P x) ~[ (P x) ] ]", "g_outer")
    applied = _apply(client, sid, "IT-", selected_elements=[_edge(egi, "P", 2)])
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid), parse_egif("*x ~[ (P x) ~[ ] ]"))
    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "DEITERATE_JOINED"
    moves = _vouched(step, source, result)
    assert moves[0] == "SPLIT_VERTEX" and moves[-1] == "MERGE_VERTICES" and "IT-" in moves


def test_a_closed_copy_is_still_one_deiteration(client, isolated_tomos):
    """A copy with a line of its own is what one iteration inserts: IT−, one
    step, recorded under its own name."""
    sid, egi = _open(client, isolated_tomos, "(P *x) ~[ (P *y) ]", "g_closed")
    cut = _cut(egi, 1)
    applied = _apply(client, sid, "IT-", selected_elements=sorted(egi.area[cut]))
    assert applied["success"] is True, applied.get("error")
    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "IT-"
    assert _vouched(step, source, result) == ["IT-"]
    assert "derivation" not in step.parameters


def test_ink_that_copies_nothing_is_still_refused(client, isolated_tomos):
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "g_nocopy")
    refused = _apply(client, sid, "IT-", selected_elements=[_edge(egi, "Q", 1)])
    assert refused["success"] is False
    assert refused["error"]["code"] == "RULE_PRECONDITION_FAILED"
    assert "DEITERATE_JOINED" not in refused["error"]["message"]
    assert same_graph(_egi(isolated_tomos, sid), egi)
    assert _session(isolated_tomos, sid).chain.steps == []


def test_the_check_says_what_the_deiterate_button_will_record(client, isolated_tomos):
    """Charter P5: the label is there before the click, from the same code
    that will act. Nothing is changed by asking."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (P x) ]", "g_check")
    verdict = _check(client, sid, "IT-", selected_elements=[_edge(egi, "P", 1)])
    assert verdict["legal"] is True, verdict
    gesture = verdict["gesture"]
    assert gesture["records"] == "DEITERATE_JOINED"
    assert gesture["steps"] == [
        "SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-", "MERGE_VERTICES"]
    assert "line of identity" in gesture["label"] and "5" in gesture["label"]
    assert same_graph(_egi(isolated_tomos, sid), egi)
    assert _session(isolated_tomos, sid).chain.steps == []


def _performed():
    """Certificates the door has tallied as performed — every way but a dry run's."""
    from calculus_certify import OBSERVED
    return sum(n for (way, _rule, _dau, _status), n in OBSERVED.counts.items()
               if not way.endswith(":dry-run"))


def _previewed():
    from calculus_certify import OBSERVED
    return sum(n for (way, _rule, _dau, _status), n in OBSERVED.counts.items()
               if way.endswith(":dry-run"))


def test_asking_what_a_gesture_will_do_is_tallied_as_a_dry_run(client, isolated_tomos):
    """The check performs the derived rule and throws its result away. The
    door's tally keeps a dry run apart from a move that was made, and that
    holds for a derived rule's five steps as for the protocol's one."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (P x) ]", "g_tally")
    selection = [_edge(egi, "P", 1)]
    made, asked = _performed(), _previewed()
    assert _check(client, sid, "IT-", selected_elements=selection)["legal"] is True
    assert _performed() == made                       # nothing was performed
    assert _previewed() == asked + 5                  # the five steps, asked about
    shown = client.post(f"/ergasterion/sessions/{sid}/deiteration-original",
                        json={"selected_elements": selection}).json()
    assert shown["data"]["gesture"]["records"] == "DEITERATE_JOINED"
    assert _performed() == made
    assert _apply(client, sid, "IT-", selected_elements=selection)["success"] is True
    assert _performed() == made + 5                   # and now it was


def test_asking_about_an_iteration_is_tallied_as_a_dry_run(client, isolated_tomos):
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "g_tally_plus")
    made = _performed()
    verdict = _check(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                     target_area=_cut(egi, 1))
    assert verdict["gesture"]["records"] == "ITERATE_AND_JOIN"
    assert _performed() == made


def test_the_check_of_a_plain_deiteration_names_one_step(client, isolated_tomos):
    sid, egi = _open(client, isolated_tomos, "(P *x) ~[ (P *y) ]", "g_check_plain")
    verdict = _check(client, sid, "IT-",
                     selected_elements=sorted(egi.area[_cut(egi, 1)]))
    assert verdict["legal"] is True
    assert verdict["gesture"] == {"records": "IT-", "steps": ["IT-"], "label": ""}


def test_the_original_of_ink_on_a_shared_line_is_shown(client, isolated_tomos):
    """The workshop highlights why a deiteration is licensed. For ink on a
    shared line that is the twin on the same line."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (P x) ]", "g_shown")
    outer, inner = _edge(egi, "P", 0), _edge(egi, "P", 1)
    shown = client.post(f"/ergasterion/sessions/{sid}/deiteration-original",
                        json={"selected_elements": [inner]}).json()["data"]
    assert shown["found"] is True and shown["valid"] is True
    assert shown["original_elements"] == [outer]
    assert shown["gesture"]["records"] == "DEITERATE_JOINED"


# --------------------------------------------------------------------------- #
# R23 — iteration along the line                                               #
# --------------------------------------------------------------------------- #


def test_an_edge_iterated_into_a_cut_stays_on_its_line(client, isolated_tomos):
    """Peirce's iteration: ``(P x)`` named by its edge is copied into the cut
    on the same line of identity. Dau's steps are the record."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "i_line")
    edge, cut = _edge(egi, "P", 0), _cut(egi, 1)
    (line,) = [v.id for v in egi.V]

    applied = _apply(client, sid, "IT+", selected_elements=[edge], target_area=cut)
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid), parse_egif("*x (P x) ~[ (P x) (Q x) ]"))

    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "ITERATE_AND_JOIN"
    steps = ["ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]
    assert step.parameters["derivation"] == steps
    assert step.parameters["joins"] == [line]
    assert _vouched(step, source, result) == steps
    assert same_graph(replay_step(source, step.parameters), result)


def test_the_separate_copy_is_the_named_alternative(client, isolated_tomos):
    """Dau's one iteration, asked for by name: the copy on a line of its own."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "i_separate")
    applied = _apply(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                     target_area=_cut(egi, 1), iteration_form="separate")
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid),
                      parse_egif("*x (P x) ~[ *y (P y) (Q x) ]"))
    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "IT+"
    assert _vouched(step, source, result) == ["IT+"]


def test_a_line_that_is_named_is_copied(client, isolated_tomos):
    """The selection is taken as named (R12): name the line with its edge and
    the line is copied; nothing is joined, and the step is one IT+."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "i_named")
    (line,) = [v.id for v in egi.V]
    applied = _apply(client, sid, "IT+",
                     selected_elements=sorted([line, _edge(egi, "P", 0)]),
                     target_area=_cut(egi, 1))
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid),
                      parse_egif("*x (P x) ~[ *y (P y) (Q x) ]"))
    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "IT+"
    assert _vouched(step, source, result) == ["IT+"]


def test_ink_with_no_line_is_one_iteration(client, isolated_tomos):
    sid, egi = _open(client, isolated_tomos, "(P) ~[ (Q) ]", "i_alpha")
    applied = _apply(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                     target_area=_cut(egi, 1))
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid), parse_egif("(P) ~[ (P) (Q) ]"))
    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "IT+"
    assert _vouched(step, source, result) == ["IT+"]


def test_a_named_atom_iterated_stays_on_its_name(client, isolated_tomos):
    """One constant, one line: the copy of ``(P "a")`` hooks the vertex named
    a that the original hooks, as the parser would give it."""
    sid, egi = _open(client, isolated_tomos, '(P "a") ~[ (Q "a") ]', "i_name")
    applied = _apply(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                     target_area=_cut(egi, 1))
    assert applied["success"] is True, applied.get("error")
    after = _egi(isolated_tomos, sid)
    assert same_graph(after, parse_egif('(P "a") ~[ (P "a") (Q "a") ]'))
    assert len(after.V) == 1
    assert _last_step(isolated_tomos, sid)[0].rule_name == "ITERATE_AND_JOIN"


def test_a_cut_iterated_keeps_the_lines_it_reaches(client, isolated_tomos):
    """A cut named alone brings its contents; the line its ink hooks stands
    outside it and is not named, so the copy reaches the same line."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ] ~[ (R) ]", "i_cut")
    source_cut = egi.get_context(_edge(egi, "Q", 1))
    target_cut = egi.get_context(_edge(egi, "R", 1))
    applied = _apply(client, sid, "IT+", selected_elements=[source_cut],
                     target_area=target_cut)
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid),
                      parse_egif("*x (P x) ~[ (Q x) ] ~[ (R) ~[ (Q x) ] ]"))
    assert _last_step(isolated_tomos, sid)[0].rule_name == "ITERATE_AND_JOIN"


def test_an_edge_on_a_line_from_further_out_is_iterated(client, isolated_tomos):
    """R21's case. By the default it is performed; as Dau's one iteration it is
    refused, an edge on a line from outside being in no subgraph (Def 12.10)."""
    sid, egi = _open(client, isolated_tomos, "*x ~[ (P x) ~[ (Q) ] ]", "i_outer")
    edge, inner = _edge(egi, "P", 1), _cut(egi, 2)

    refused = _apply(client, sid, "IT+", selected_elements=[edge], target_area=inner,
                     iteration_form="separate")
    assert refused["success"] is False
    assert refused["error"]["code"] == "RULE_PRECONDITION_FAILED"
    assert same_graph(_egi(isolated_tomos, sid), egi)

    applied = _apply(client, sid, "IT+", selected_elements=[edge], target_area=inner)
    assert applied["success"] is True, applied.get("error")
    assert same_graph(_egi(isolated_tomos, sid),
                      parse_egif("*x ~[ (P x) ~[ (P x) (Q) ] ]"))
    step, source, result = _last_step(isolated_tomos, sid)
    assert step.rule_name == "ITERATE_AND_JOIN"
    moves = _vouched(step, source, result)
    assert moves[0] == "SPLIT_VERTEX" and "IT+" in moves


def test_a_destination_iteration_cannot_reach_is_refused_in_either_form(
        client, isolated_tomos):
    """Iteration copies into the subgraph's own context or one it encloses
    (Def 15.2, p.164). Out of a cut is neither; nothing is recorded."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "i_outward")
    inner = _edge(egi, "Q", 1)
    for form in ({}, {"iteration_form": "separate"}):
        refused = _apply(client, sid, "IT+", selected_elements=[inner],
                         target_area=egi.sheet, **form)
        assert refused["success"] is False, form
        assert same_graph(_egi(isolated_tomos, sid), egi)
    assert _session(isolated_tomos, sid).chain.steps == []


def test_a_form_the_workshop_does_not_know_is_refused(client, isolated_tomos):
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "i_form")
    refused = _apply(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                     target_area=_cut(egi, 1), iteration_form="sideways")
    assert refused["success"] is False
    assert "sideways" in refused["error"]["message"]
    assert same_graph(_egi(isolated_tomos, sid), egi)


def test_the_check_says_what_the_iterate_button_will_record(client, isolated_tomos):
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "i_check")
    parameters = dict(selected_elements=[_edge(egi, "P", 0)], target_area=_cut(egi, 1))

    verdict = _check(client, sid, "IT+", **parameters)
    assert verdict["legal"] is True, verdict
    gesture = verdict["gesture"]
    assert gesture["records"] == "ITERATE_AND_JOIN"
    assert gesture["steps"] == ["ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]
    assert "line of identity" in gesture["label"] and "4" in gesture["label"]
    # the named alternative is offered where there is a difference to offer
    assert gesture["alternative"] == {"iteration_form": "separate", "legal": True}

    separate = _check(client, sid, "IT+", iteration_form="separate", **parameters)
    assert separate["legal"] is True
    assert separate["gesture"]["records"] == "IT+"
    assert same_graph(_egi(isolated_tomos, sid), egi)


def test_the_check_offers_no_alternative_where_the_two_forms_are_one(
        client, isolated_tomos):
    sid, egi = _open(client, isolated_tomos, "(P) ~[ (Q) ]", "i_check_alpha")
    verdict = _check(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                     target_area=_cut(egi, 1))
    assert verdict["legal"] is True
    assert verdict["gesture"] == {"records": "IT+", "steps": ["IT+"], "label": ""}


# --------------------------------------------------------------------------- #
# the two gestures undo one another, and the record stands                     #
# --------------------------------------------------------------------------- #


def test_iterate_then_deiterate_returns_the_graph(client, isolated_tomos):
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "round")
    assert _apply(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                  target_area=_cut(egi, 1))["success"] is True
    between = _egi(isolated_tomos, sid)
    assert _apply(client, sid, "IT-",
                  selected_elements=[_edge(between, "P", 1)])["success"] is True
    assert same_graph(_egi(isolated_tomos, sid), egi)

    chain = _session(isolated_tomos, sid).chain
    assert [s.rule_name for s in chain.steps] == ["ITERATE_AND_JOIN", "DEITERATE_JOINED"]
    report = certificate_record.chain_report(chain)
    assert [r.standing for r in report] == [certificate_record.CERTIFIED] * 2


def test_every_state_a_gesture_leaves_is_drawn_and_attested(client, isolated_tomos):
    """The correspondence clause (LINEAR_GRAPHICAL_CORRESPONDENCE §3.3): the
    route lays out and attests what it serves; the drawing read back is the
    graph."""
    from eg_reader import read_drawing, reading_matches_egi

    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ]", "drawn")
    applied = _apply(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                     target_area=_cut(egi, 1))
    assert applied["success"] is True and "<svg" in applied["data"]["svg"]
    session = _session(isolated_tomos, sid)
    assert reading_matches_egi(read_drawing(session.current_layout_dto), session.current_egi)

    after = session.current_egi
    applied = _apply(client, sid, "IT-", selected_elements=[_edge(after, "P", 1)])
    assert applied["success"] is True and "<svg" in applied["data"]["svg"]
    session = _session(isolated_tomos, sid)
    assert reading_matches_egi(read_drawing(session.current_layout_dto), session.current_egi)


# --------------------------------------------------------------------------- #
# what the page is told                                                       #
# --------------------------------------------------------------------------- #


def test_the_step_list_names_a_derived_step_and_shows_its_steps(client, isolated_tomos):
    """Nothing of the record is hidden: the step list carries the name a user
    reads and the steps the press amounted to. A one-rule step carries
    neither — its rule name is its name."""
    sid, egi = _open(client, isolated_tomos, "*x (P x) ~[ (Q x) ] (R)", "listed")
    applied = _apply(client, sid, "IT+", selected_elements=[_edge(egi, "P", 0)],
                     target_area=_cut(egi, 1))
    assert applied["success"] is True, applied.get("error")
    assert applied["data"]["performed"]["records"] == "ITERATE_AND_JOIN"
    (derived,) = applied["data"]["chain"]["steps"]
    assert derived["rule_name"] == "ITERATE_AND_JOIN"
    assert derived["display_name"] == "Iterate along the line"
    assert derived["derivation"] == [
        "ITERATE_VERTEX", "IT+", "MERGE_VERTICES", "MERGE_VERTICES"]

    after = _egi(isolated_tomos, sid)
    applied = _apply(client, sid, "IT+", selected_elements=[_edge(after, "R", 0)],
                     target_area=_cut(after, 1))
    assert applied["success"] is True, applied.get("error")
    assert applied["data"]["performed"] == {"records": "IT+", "steps": ["IT+"], "label": ""}
    plain = applied["data"]["chain"]["steps"][-1]
    assert plain["rule_name"] == "IT+"
    assert "display_name" not in plain and "derivation" not in plain


def test_the_page_offers_the_separate_copy_and_says_what_was_recorded():
    """The workshop page, read as text (the browser tests are skipped where no
    browser is installed): the alternative form has a control, its value
    reaches both the check and the apply, and the label and the recorded steps
    have a place to be shown."""
    from pathlib import Path

    page = (Path(__file__).resolve().parent.parent
            / "src" / "web_viewer" / "ergasterion.html").read_text()
    assert 'id="param-iteration-separate"' in page
    assert "iteration_form" in page
    assert 'id="gesture-note"' in page
    assert "display_name" in page and "derivation" in page
    buttons = (Path(__file__).resolve().parent.parent
               / "src" / "web_viewer" / "js" / "rule-buttons.js").read_text()
    assert "onVerdicts" in buttons
