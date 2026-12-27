import json
from collections.abc import Callable
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any, LiteralString

import psycopg
import pytest

from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.api.save_views import replayed
from gotobeds_app.content import load_calendar
from gotobeds_app.saves.interface import MAX_COMMANDS, Command, Info, Snapshot, Stored
from gotobeds_app.saves.rules import rules_digest
from gotobeds_app.services import Services
from tests.guided import FIRST

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def start(make_client: Maker) -> tuple[TestClient, int]:
    client = make_client(1)
    return client, client.post("/api/saves", headers=W).json()["save_id"]


FIRST_SERVE: dict[str, object] = {"visit": FIRST.visit, "condition": FIRST.condition, "remedy": FIRST.remedy}
"""The guided First's neutral answer: the engine holds the day until she is answered."""


def test_commands_append_and_the_state_is_what_replay_gives(make_client: Maker):
    client, save_id = start(make_client)
    url = f"/api/saves/{save_id}/commands"
    assert client.post(url, headers=W, json={"after": 0, "kind": "serve", "payload": FIRST_SERVE}).status_code == 200
    after = client.post(url, headers=W, json={"after": 1, "kind": "wait", "payload": {"hours": 1}}).json()["state"]
    assert (after["commands"], after["hours_left"]) == (2, engine.SLOT_HOURS[engine.Slot.MORNING] - 1)
    last = after
    for n in range(2, 5):
        last = client.post(url, headers=W, json={"after": n, "kind": "end_slot", "payload": {}}).json()["state"]
    assert (last["day"], last["weekday"], last["slot"]) == (2, "tuesday", "night")
    assert client.get(f"/api/saves/{save_id}/state").json() == last
    assert client.get(f"/api/saves/{save_id}").json()["commands"] == 5


def test_a_stale_after_and_a_refused_command_write_nothing(make_client: Maker):
    client, save_id = start(make_client)
    url = f"/api/saves/{save_id}/commands"
    stale = client.post(url, headers=W, json={"after": 3, "kind": "wait", "payload": {"hours": 1}})
    assert (stale.status_code, stale.json()) == (409, {"error": "stale"})
    held = client.post(url, headers=W, json={"after": 0, "kind": "wait", "payload": {"hours": 1}})
    assert (held.status_code, held.json()) == (422, {"error": "guided_open"})
    assert client.post(url, headers=W, json={"after": 0, "kind": "serve", "payload": FIRST_SERVE}).status_code == 200
    refused = client.post(url, headers=W, json={"after": 1, "kind": "wait", "payload": {"hours": 99}})
    assert (refused.status_code, refused.json()) == (422, {"error": "not_enough_hours"})
    unknown = client.post(url, headers=W, json={"after": 1, "kind": "fly", "payload": {}})
    assert (unknown.status_code, unknown.json()) == (422, {"error": "unknown_command"})
    assert client.get(f"/api/saves/{save_id}/state").json()["commands"] == 1


def test_someone_elses_save_and_no_session_are_not_found(make_client: Maker):
    _, save_id = start(make_client)
    stranger = make_client(1)
    assert stranger.get(f"/api/saves/{save_id}/state").status_code == 404
    posted = stranger.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": 0, "kind": "end_slot", "payload": {}})
    assert posted.status_code == 404


def test_a_stored_log_the_rules_refuse_is_a_defect_not_a_refusal():
    at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    stored = Stored(info=Info(save_id=1, number=1, created_at=at, updated_at=at, commands=1), seed=1,
                    tail=(Command("wait", {"hours": 99}),))
    with pytest.raises(RuntimeError) as defect:
        replayed(stored, engine.World(load_calendar()), lambda reason: stored)
    assert isinstance(defect.value.__cause__, engine.Refused)


def _snapshot_sql(db_url: str, sql: LiteralString, **params: object) -> list[tuple[Any, ...]]:
    with psycopg.connect(db_url, autocommit=True) as conn:
        found = conn.execute(sql, params)
        return [tuple(r) for r in found.fetchall()] if found.description else []


def test_each_command_leaves_the_state_it_reached_as_the_saves_checkpoint_and_every_build_reads_the_state_from_it(
        make_client: Maker, db_url: str):
    client, save_id = start(make_client)
    url = f"/api/saves/{save_id}/commands"
    client.post(url, headers=W, json={"after": 0, "kind": "serve", "payload": FIRST_SERVE})
    client.post(url, headers=W, json={"after": 1, "kind": "wait", "payload": {"hours": 1}})
    client.post(url, headers=W, json={"after": 2, "kind": "end_slot", "payload": {}})
    true = client.get(f"/api/saves/{save_id}/state").json()
    [(position, fmt, rules, release, state)] = _snapshot_sql(
        db_url, "SELECT position, format, rules, release, state FROM save_checkpoints")
    assert (position, fmt, rules, release) == (3, engine.FORMAT, rules_digest(), 1)
    assert (state["day"], state["slot"], state["hours_left"]) == (true["day"], true["slot"], true["hours_left"])
    planted = json.dumps(state | {"hours_left": 1})
    _snapshot_sql(db_url, "UPDATE save_checkpoints SET state = %(s)s::jsonb", s=planted)
    assert client.get(f"/api/saves/{save_id}/state").json()["hours_left"] == 1
    _snapshot_sql(db_url, "UPDATE save_checkpoints SET rules = 'another build'")
    assert client.get(f"/api/saves/{save_id}/state").json()["hours_left"] == 1
    _snapshot_sql(db_url, "UPDATE save_checkpoints SET format = %(f)s", f=engine.FORMAT + 1)
    assert client.get(f"/api/saves/{save_id}/state").json() == true


def test_a_snapshot_and_the_log_after_it_replay_to_what_the_whole_log_gives():
    world = engine.World(load_calendar())
    log = (engine.Wait(1), engine.EndSlot(), engine.Wait(2), engine.EndSlot(), engine.EndSlot())
    at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    wire = tuple(Command(*engine.to_wire(c)) for c in log)
    info = Info(save_id=1, number=1, created_at=at, updated_at=at, commands=len(log))
    whole = engine.replay(7, log, world)
    for n in range(len(log) + 1):
        snapshot = Snapshot(n, engine.state_to_wire(engine.replay(7, log[:n], world)))
        stored = Stored(info=info, seed=7, tail=wire[n:], snapshot=snapshot)
        assert replayed(stored, world, lambda reason: stored)[1] == whole


def test_a_save_at_its_cap_refuses_a_command_as_a_422_and_its_log_is_left_alone(make_client: Maker, db_url: str):
    client, save_id = start(make_client)
    svc: Services = getattr(client.app, "state").services
    [(seed,)] = _snapshot_sql(db_url, "SELECT seed FROM saves WHERE id = %(s)s", s=save_id)
    begun = engine.replay(seed, [], svc.world)
    toggled = engine.apply(engine.apply(begun, engine.IntroduceShop(True), svc.world), engine.IntroduceShop(False), svc.world)
    assert toggled == replace(begun, turn=2)  # so the state after an even run of toggles is the first with its turn moved
    on, off = (json.dumps(engine.to_wire(engine.IntroduceShop(v))[1]) for v in (True, False))
    _snapshot_sql(db_url, "INSERT INTO save_commands (save_id, position, kind, payload) SELECT %(s)s, g, 'introduce_shop',"
                  " CASE WHEN g %% 2 = 0 THEN %(on)s::jsonb ELSE %(off)s::jsonb END FROM generate_series(0, %(n)s - 1) AS g",
                  s=save_id, n=MAX_COMMANDS, on=on, off=off)
    _snapshot_sql(db_url, "UPDATE saves SET commands = %(n)s WHERE id = %(s)s", s=save_id, n=MAX_COMMANDS)
    _snapshot_sql(db_url, "INSERT INTO save_snapshots (save_id, position, rules, state) VALUES (%(s)s, %(n)s, %(r)s, %(w)s::jsonb)",
                  s=save_id, n=MAX_COMMANDS, r=rules_digest(),
                  w=json.dumps(engine.state_to_wire(replace(begun, turn=MAX_COMMANDS))))
    counted = ("SELECT s.commands, (SELECT count(*) FROM save_commands c WHERE c.save_id = s.id), p.position"
               " FROM saves s JOIN save_snapshots p ON p.save_id = s.id")
    assert _snapshot_sql(db_url, counted) == [(MAX_COMMANDS, MAX_COMMANDS, MAX_COMMANDS)]
    refused = client.post(f"/api/saves/{save_id}/commands", headers=W,
                          json={"after": MAX_COMMANDS, "kind": "introduce_shop", "payload": {"on": True}})
    assert (refused.status_code, refused.json()) == (422, {"error": "log_full"})
    assert _snapshot_sql(db_url, counted) == [(MAX_COMMANDS, MAX_COMMANDS, MAX_COMMANDS)]
    assert client.get(f"/api/saves/{save_id}").json()["commands"] == MAX_COMMANDS
