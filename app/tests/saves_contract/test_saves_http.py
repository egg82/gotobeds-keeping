"""The saves routes over HTTP: one account per cookie, errors as {"error": code}."""
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.api.app import create_app
from tests.pg import StepClock
from tests.saves_contract.world import cmd, pg_world

W = {"Origin": "https://testserver"}
INFO_KEYS = {"save_id", "number", "created_at", "updated_at", "commands", "summary"}
Maker = Callable[[int], TestClient]


def test_listing_without_a_session_is_empty_and_makes_no_account(make_client: Maker):
    client = make_client(1)
    assert client.get("/api/saves").json() == {"saves": [], "max_saves": 5}
    assert client.get("/api/me").json() == {"account": False}


def test_post_makes_the_account_and_the_save_then_get_list_and_delete_agree(make_client: Maker):
    client = make_client(1)
    made = client.post("/api/saves", headers=W)
    assert made.status_code == 201
    info = made.json()
    assert set(info) == INFO_KEYS and info["commands"] == 0
    assert client.get("/api/me").json() == {"account": True}
    assert client.get("/api/saves").json() == {"saves": [info], "max_saves": 5}
    assert client.get(f"/api/saves/{info['save_id']}").json() == info
    assert client.delete(f"/api/saves/{info['save_id']}", headers=W).status_code == 204
    gone = client.get(f"/api/saves/{info['save_id']}")
    assert (gone.status_code, gone.json()) == (404, {"error": "not_found"})
    assert client.delete(f"/api/saves/{info['save_id']}", headers=W).status_code == 404
    assert client.get("/api/saves").json()["saves"] == []


def test_a_sixth_save_is_a_409(make_client: Maker):
    client = make_client(1)
    for _ in range(5):
        assert client.post("/api/saves", headers=W).status_code == 201
    over = client.post("/api/saves", headers=W)
    assert (over.status_code, over.json()) == (409, {"error": "too_many_saves"})
    assert len(client.get("/api/saves").json()["saves"]) == 5


def test_another_browsers_save_is_a_404_for_get_and_delete(make_client: Maker):
    owner, stranger = make_client(1), make_client(1)
    save_id = owner.post("/api/saves", headers=W).json()["save_id"]
    stranger.post("/api/saves", headers=W)
    for response in (stranger.get(f"/api/saves/{save_id}"), stranger.delete(f"/api/saves/{save_id}", headers=W)):
        assert (response.status_code, response.json()) == (404, {"error": "not_found"})
    assert owner.get(f"/api/saves/{save_id}").status_code == 200
    assert make_client(1).get(f"/api/saves/{save_id}").status_code == 404


def test_a_save_last_written_by_a_newer_build_is_a_503_for_an_older_one(db_url: str, make_client: Maker):
    closers: list[Callable[[], None]] = []
    world = pg_world(db_url, StepClock(), closers)
    try:
        made = world.accounts.create()
        save = world.saves.create(made.account_id)
        world.make_saves(5).append(made.account_id, save.save_id, 0, [cmd("end_slot")])
    finally:
        for close in closers:
            close()
    for release, status in ((4, 503), (5, 200), (6, 200)):
        client = make_client(release)
        client.cookies.set("__Host-gotobeds_session", made.token)
        response = client.get(f"/api/saves/{save.save_id}")
        assert response.status_code == status, release
        if status == 503:
            assert response.json() == {"error": "save_unavailable"}
            assert "retry-after" in response.headers


def test_without_a_database_a_write_is_a_503_with_retry_after(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    with TestClient(create_app(), base_url="https://testserver") as client:
        response = client.post("/api/saves", headers=W)
    assert (response.status_code, response.json()) == (503, {"error": "save_unavailable"})
    assert "retry-after" in response.headers


def test_a_save_a_newer_build_wrote_is_listed_without_a_summary_by_an_older_one(db_url: str, make_client: Maker):
    closers: list[Callable[[], None]] = []
    world = pg_world(db_url, StepClock(), closers)
    try:
        made = world.accounts.create()
        world.saves.create(made.account_id)
        newer = world.saves.create(made.account_id)
        world.make_saves(5).append(made.account_id, newer.save_id, 0, [cmd("end_slot")])
    finally:
        for close in closers:
            close()
    client = make_client(4)
    client.cookies.set("__Host-gotobeds_session", made.token)
    listed = client.get("/api/saves").json()["saves"]
    assert [(s["number"], s["summary"] is None) for s in listed] == [(1, False), (2, True)]


def test_a_save_whose_log_the_rules_refuse_is_listed_without_a_summary_and_the_list_still_loads(
        db_url: str, make_client: Maker, caplog: pytest.LogCaptureFixture):
    closers: list[Callable[[], None]] = []
    world = pg_world(db_url, StepClock(), closers)
    try:
        made = world.accounts.create()
        world.saves.create(made.account_id)
        broken = world.saves.create(made.account_id)
        world.saves.append(made.account_id, broken.save_id, 0, [cmd("serve", visit="nobody_here", remedy="x", condition="y")])
    finally:
        for close in closers:
            close()
    client = make_client(4)
    client.cookies.set("__Host-gotobeds_session", made.token)
    response = client.get("/api/saves")
    assert response.status_code == 200
    assert [(s["number"], s["summary"] is None) for s in response.json()["saves"]] == [(1, False), (2, True)]
    [line] = [getattr(r, "fields", {}) for r in caplog.records if r.getMessage() == "save.replay_refused"]
    assert (line["save"], line["position"], line["reason"]) == (broken.save_id, 0, "not_here")
    opened = client.get(f"/api/saves/{broken.save_id}/state")
    assert (opened.status_code, opened.json()) == (503, {"error": "save_refused"})
