"""What observe mode finds on production's own paths, held as it stands.

The Phase 2 gate — the kernel rejects exactly what the calculus ledger
describes — is a statement about the moves the calculus suite tries. Production
reaches the engine by other roads too, and changes graphs in places no rule is
named. Each departure found there is reproduced here and pinned, by name, so
that it is neither lost nor fixed without someone noticing: a test below that
starts failing because its departure is gone is the signal to retire it.

Found by running the whole suite with ``ARISBE_CERTIFY_LOG`` set, which records
for every certificate the kernel did not accept the caller that asked for the
move. Outside the calculus suite that run held 11,315 such certificates: 11,101
from ``_join_admitted_individuals``, 204 from ``retract_from_m``, and 10 from
test code, the MCP verifier's tests and one dry run.

Two of the four found then were retired on 2026-11-26 (Phase 3, item 1), and
their tests below now hold the repaired behaviour instead: admission and
discharge join a shared individual's lines by Dau's constant rules and the
checked merge, every step certified and recorded. A third went the same day
with item 2: ERA takes an atom's edge only, and retraction erases the vertex
that leaves isolated as its own certified step.

``KNOWN_DEPARTURES`` is the register. It is the counterpart, for production
paths, of ``tests/calculus_ledger.json`` for the suite's moves.
"""
import json
from collections import Counter
from pathlib import Path

import pytest

import calculus_certify
import dau_kernel
import derived_rules
import egi_io
import world_scroll
from calculus_certify import Act, certify
from dau_kernel import ACCEPTED, REJECTED
from egif_parser_dau import parse_egif

ROOT = Path(__file__).resolve().parent.parent

KNOWN_DEPARTURES = {}
"""Empty since 2026-11-28. Four entries were held here and each was retired by
the change that made its road Dau's own; the tests below hold them as positive
cases. A new production departure is added here with a test that reproduces
it, its docstring opening ``KNOWN_DEPARTURES["<key>"]``."""


class _Recorder:
    """Every certificate issued while it is installed, with the graph it was
    issued on and the graph it vouches for: (certificate, g, h)."""

    def __init__(self, monkeypatch):
        self.seen = []
        original = calculus_certify._observe

        def observe(way, rule, g, h, move, may_raise=True):
            cert = original(way, rule, g, h, move, may_raise)
            self.seen.append((cert, g, h))
            return cert

        monkeypatch.setattr(calculus_certify, "_observe", observe)


def _in_custody(seen, first, last) -> bool:
    """R9: each certificate is issued on the graph the one before vouched
    for, from ``first`` to ``last`` — nothing changed a graph in between."""
    graphs = [first] + [h for _c, _g, h in seen]
    return all(g is before for (_c, g, _h), before in zip(seen, graphs)) and graphs[-1] is last


def test_admitting_a_fact_joins_the_named_vertex_by_rules_the_kernel_accepts(monkeypatch):
    """Was KNOWN_DEPARTURES["admit-joins-a-named-vertex"], retired 2026-11-26:
    the join was one unchecked merge of a named vertex, which the kernel
    rejected, inside a step recorded as INS alone. It is now Dau's own road —
    a vertex of that name at W, then each mention linked to it and merged
    into it — and the record says so."""
    resident, scroll = world_scroll.wrap_m(parse_egif('(bird "Rex")'))
    recorder = _Recorder(monkeypatch)
    admitted, derivation = world_scroll.enlarge_m_recorded(resident, '(white "Rex")')
    certs = [(c.way, c.steps[0].rule, c.status) for c, _g, _h in recorder.seen]
    assert certs == [("protocol", "INS", ACCEPTED),
                     ("engine", "CONSTANT_EXISTENCE", ACCEPTED),
                     ("engine", "CONSTANT_IDENTITY", ACCEPTED),
                     ("merge-checked", "MERGE_VERTICES", ACCEPTED),
                     ("engine", "CONSTANT_IDENTITY", ACCEPTED),
                     ("merge-checked", "MERGE_VERTICES", ACCEPTED)]
    assert derivation == [rule for _way, rule, _status in certs]
    assert _in_custody(recorder.seen, resident, admitted)
    assert sum(1 for v in admitted.V if v.label == "Rex") == 1
    assert sum(1 for v in recorder.seen[0][2].V if v.label == "Rex") == 2


def test_discharge_returns_the_graph_its_last_certificate_vouched_for(monkeypatch):
    """Was KNOWN_DEPARTURES["discharge-normalises-constants-unrecorded"],
    retired 2026-11-26: the discharge ran a normaliser after its last rule, so
    the graph it returned was not the graph any certificate covered. The join
    is now two more certified steps, and the chain of custody holds end to end.

    Since R13 (2026-11-28) the M′ copy, which stands on M's own line, is
    deiterated by ``deiterate_joined`` — split, split, deiterate, merge —
    where one IT- stood; the rider's IT- and the rest are as they were."""
    resident, _scroll = world_scroll.wrap_m(parse_egif('(bird "Rex")'))
    entertained, _ = world_scroll.entertain_episode(resident, '(flies "Rex")')
    recorder = _Recorder(monkeypatch)
    discharged, derivation = world_scroll.discharge_episode(entertained, '(flies "Rex")')
    assert derivation == ["SPLIT_VERTEX", "SPLIT_VERTEX", "ORIENT_IDENTITY", "IT-",
                          "MERGE_VERTICES", "IT-", "DC-", "CONSTANT_IDENTITY", "MERGE_VERTICES"]
    assert [(c.steps[0].rule, c.status) for c, _g, _h in recorder.seen] == [
        (rule, ACCEPTED) for rule in derivation]
    assert _in_custody(recorder.seen, entertained, discharged)
    assert sum(1 for v in discharged.V if v.label == "Rex") == 1


def _barbara():
    g = parse_egif("~[ (M *x) ~[ (P x) ] ] ~[ (S *y) ~[ (M y) ] ]")
    cuts = {c.id for c in g.Cut}

    def sheet_cut(relation):
        return next(c for c in g.area[g.sheet]
                    if any(g.rel.get(e) == relation for e in g.area[c]))

    every_m_is_p, every_s_is_m = sheet_cut("M"), sheet_cut("S")
    inner = next(x for x in g.area[every_s_is_m] if x in cuts)
    y = g.nu[next(e for e in g.area[inner] if g.rel.get(e) == "M")][0]
    return g, every_m_is_p, every_s_is_m, inner, y


def test_universal_instantiation_joins_its_copy_by_rules_the_kernel_accepts(monkeypatch):
    """Was KNOWN_DEPARTURES["ui-scribes-its-identity-edge-by-no-rule"], retired
    2026-11-28: between an accepted iteration and an accepted merge the
    identity edge was scribed with the data model's own ``with_edge``, named by
    no rule and checked by nothing. It is now an edge insertion (Def 15.2,
    p.163), which the engine refuses in a positive context, and the three
    certificates join up. Barbara's step: every M is P iterated into every S
    is M, and the lines joined."""
    g, every_m_is_p, _every_s_is_m, inner, y = _barbara()
    recorder = _Recorder(monkeypatch)
    h = derived_rules.universal_instantiation(
        g, universal_cut=every_m_is_p, target_area=inner, join_vertex=y)
    assert [(c.steps[0].rule, c.status) for c, _g, _h in recorder.seen] == [
        ("IT+", ACCEPTED), ("INS_EDGE", ACCEPTED), ("MERGE_VERTICES", ACCEPTED)]
    assert _in_custody(recorder.seen, g, h)
    assert dau_kernel.same_graph(h, parse_egif(
        "~[ (M *x) ~[ (P x) ] ] ~[ (S *y) ~[ (M y) ~[ (M y) ~[ (P y) ] ] ] ]"))


def test_universal_instantiation_into_a_negative_area_is_refused():
    """The copy's own area is then positive, and joining its line to one
    outside is an assertion made in a positive context: instantiating a
    universal that stands under a negation is no inference. Until 2026-11-28
    the edge was scribed there unasked."""
    g, every_m_is_p, every_s_is_m, _inner, _y = _barbara()
    s_line = g.nu[next(e for e in g.area[every_s_is_m] if g.rel.get(e) == "S")][0]
    with pytest.raises(AssertionError, match="only into a negative context"):
        derived_rules.universal_instantiation(
            g, universal_cut=every_m_is_p, target_area=every_s_is_m, join_vertex=s_line)


def test_instantiating_a_universal_in_place_joins_by_rules_the_kernel_accepts(monkeypatch):
    """``instantiate_to_lines`` had the same gap: each join an edge by no rule
    and an unchecked merge. Each is now an edge insertion and a checked merge."""
    g = parse_egif('(M "a") ~[ (M *x) ~[ (P x) ] ]')
    cut = next(c for c in g.area[g.sheet] if c in {k.id for k in g.Cut})
    x = g.nu[next(e for e in g.area[cut] if g.rel.get(e) == "M")][0]
    a = next(v.id for v in g.V if v.label == "a")
    recorder = _Recorder(monkeypatch)
    h = derived_rules.instantiate_to_lines(g, universal_cut=cut, joins=[(x, a)])
    assert [(c.steps[0].rule, c.status) for c, _g, _h in recorder.seen] == [
        ("INS_EDGE", ACCEPTED), ("MERGE_VERTICES", ACCEPTED)]
    assert _in_custody(recorder.seen, g, h)
    assert dau_kernel.same_graph(h, parse_egif('(M "a") ~[ (M "a") ~[ (P "a") ] ]'))


def test_retracting_an_atom_erases_the_edge_then_the_vertex_it_isolates(monkeypatch):
    """Retired 2026-11-26 (Phase 3, item 2): the departure
    ``retract-leans-on-era-erasing-the-vertex-it-isolates``. Retraction named an
    atom's edge alone and leaned on ERA also taking the vertex the erasure
    isolated, which the kernel rejected. ERA now removes the edge only, and the
    vertex goes by its own rule; each certificate is accepted and each is issued
    on the graph the one before vouched for."""
    resident, _scroll = world_scroll.wrap_m(parse_egif('(bird "Rex") (white "Tweety")'))
    recorder = _Recorder(monkeypatch)
    retracted, derivation = world_scroll.retract_from_m(
        resident, relation="white", labels=["Tweety"])
    assert derivation == ["ERA", "CONSTANT_EXISTENCE"]
    (era, before, between), (existence, issued_on, after) = recorder.seen
    assert (era.steps[0].rule, era.status) == ("ERA", ACCEPTED)
    assert (existence.steps[0].rule, existence.status) == ("CONSTANT_EXISTENCE", ACCEPTED)
    assert (len(before.V), len(between.V), len(after.V)) == (2, 2, 1)
    assert issued_on is between and _in_custody(recorder.seen, resident, retracted)


def test_the_register_names_exactly_the_departures_reproduced_here():
    reproduced = {line.split('KNOWN_DEPARTURES["')[1].split('"]')[0]
                  for line in Path(__file__).read_text().splitlines()
                  if line.strip().startswith('"""KNOWN_DEPARTURES["')}
    assert reproduced == set(KNOWN_DEPARTURES)


# -- the corpus ---------------------------------------------------------------

SIX = {"ERA", "INS", "IT+", "IT-", "DC+", "DC-"}


def _primitive_steps():
    for chain in sorted((ROOT / "tomos").rglob("chain.jsonl")):
        states = chain.parent / "states"
        for line in chain.read_text().splitlines():
            if not line.strip():
                continue
            record = json.loads(line)
            params = record.get("parameters", {})
            if record.get("type") == "step" and params.get("rule") in SIX \
                    and not params.get("derived"):
                yield chain.parent.parent.name, record, states


def test_every_primitive_step_the_corpus_records_replays_to_an_accepted_certificate():
    """62 steps across the corpus's chains — DC+ 16, DC- 8, ERA 17, INS 12,
    IT+ 5, IT- 4 — each replayed from its recorded source state through the
    door. Each reproduces its recorded result as the one Dau move it is
    recorded as, and the kernel accepts it.

    There were 66 until the corpus was regenerated on 2026-11-28. Four were an
    IT- of a copy standing on its original's own line, which is not one
    deiteration since R13; the regeneration re-recorded them as
    DEITERATE_JOINED with the expansion ``deiterate_joined`` earns on the
    stored states (ruling R5's legacy expansion). What the tool does to such a
    step is held on the frozen chains of
    ``tests/test_regenerate_corpus_certificates.py``.

    And 62 until R21 (2026-11-29): ``barbara``'s deiteration hangs on a line
    standing outside both the copy and its original, which no subgraph holds
    (Def 12.10), and was re-recorded the same way."""
    by_rule, problems = Counter(), []
    for uod, record, states in _primitive_steps():
        params = record["parameters"]
        g = egi_io.load_egi_json(states / f"{record['from_state_id']}.egi.json")
        recorded = egi_io.load_egi_json(states / f"{record['to_state_id']}.egi.json")
        selection = tuple(params.get("selection") or ())
        by_rule[params["rule"]] += 1
        h, cert = certify(g, Act("protocol", params["rule"], selection,
                                 params.get("target_area"), params.get("egif_content")))
        if cert.status != ACCEPTED:
            problems.append((uod, record["step_id"], cert.status, cert.why))
        if not dau_kernel.same_graph(h, recorded):
            problems.append((uod, record["step_id"], "replay differs from the recorded state", ""))
    assert problems == []
    assert by_rule == {"DC+": 16, "DC-": 8, "ERA": 17, "INS": 12, "IT+": 5, "IT-": 3}
