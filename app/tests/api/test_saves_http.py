"""Smoke tests of the saves and accounts routes against a real Postgres: every entry point once, plus the cookie and
Origin rules. The services' own behaviour is the contract suites'."""
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.api.app import create_app
from tests.db.impl_fixture import Stepped

ORIGIN = {"Origin": "https://testserver"}


@pytest.fixture
def app_client(impl_url: str, impl_clock: Stepped, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient]:
    monkeypatch.setenv("DATABASE_URL", impl_url)
    with TestClient(create_app(impl_clock), base_url="https://testserver") as client:
        yield client


def second_browser(first: TestClient) -> TestClient:
    return TestClient(first.app, base_url="https://testserver")


def test_the_first_game_makes_the_account_and_sets_the_cookie(app_client: TestClient):
    assert app_client.get("/api/me").json() == {"account": False}
    assert app_client.get("/api/saves").json() == {"saves": [], "max_saves": 5}
    made = app_client.post("/api/saves", headers=ORIGIN)
    assert made.status_code == 201
    cookie = made.headers["set-cookie"].lower()
    assert "gotobeds_session=" in cookie and "httponly" in cookie and "secure" in cookie
    assert "samesite=lax" in cookie and "path=/" in cookie and f"max-age={400 * 24 * 3600}" in cookie
    info = made.json()
    assert set(info) == {"save_id", "number", "created_at", "updated_at", "commands", "summary"} and info["commands"] == 0
    assert app_client.get("/api/me").json() == {"account": True}
    assert app_client.get("/api/saves").json() == {"saves": [info], "max_saves": 5}
    assert app_client.get(f"/api/saves/{info['save_id']}").json() == info


def test_delete_and_missing_saves(app_client: TestClient):
    assert app_client.delete("/api/saves/1", headers=ORIGIN).status_code == 404
    save_id = app_client.post("/api/saves", headers=ORIGIN).json()["save_id"]
    assert app_client.delete(f"/api/saves/{save_id}", headers=ORIGIN).status_code == 204
    missing = app_client.get(f"/api/saves/{save_id}")
    assert (missing.status_code, missing.json()) == (404, {"error": "not_found"})
    assert app_client.delete(f"/api/saves/{save_id}", headers=ORIGIN).status_code == 404


def test_the_sixth_save_is_refused(app_client: TestClient):
    for _ in range(5):
        assert app_client.post("/api/saves", headers=ORIGIN).status_code == 201
    over = app_client.post("/api/saves", headers=ORIGIN)
    assert (over.status_code, over.json()) == (409, {"error": "too_many_saves"})


@pytest.mark.parametrize("headers", [{}, {"Origin": "http://testserver"}, {"Origin": "https://elsewhere.example"},
                                     {"Origin": "https://testserver.example"}])
def test_a_write_must_come_from_this_site(app_client: TestClient, headers: dict[str, str]):
    refused = app_client.post("/api/saves", headers=headers)
    assert (refused.status_code, refused.json()) == (403, {"error": "origin"})
    assert app_client.delete("/api/saves/1", headers=headers).status_code == 403
    assert app_client.get("/api/saves").json()["saves"] == []


def test_a_second_browser_joins_with_a_transfer_code(app_client: TestClient):
    assert app_client.post("/api/transfer-code", headers=ORIGIN).json() == {"error": "no_session"}
    save_id = app_client.post("/api/saves", headers=ORIGIN).json()["save_id"]
    code = app_client.post("/api/transfer-code", headers=ORIGIN)
    assert code.status_code == 200 and code.json()["expires_in_s"] == 600
    other = second_browser(app_client)
    joined = other.post("/api/join", json={"code": code.json()["code"].lower()}, headers=ORIGIN)
    assert joined.status_code == 200 and joined.json() == {"moved": 0}
    assert "gotobeds_session=" in joined.headers["set-cookie"]
    assert [s["save_id"] for s in other.get("/api/saves").json()["saves"]] == [save_id]
    again = second_browser(app_client).post("/api/join", json={"code": code.json()["code"]}, headers=ORIGIN)
    assert (again.status_code, again.json()) == (400, {"error": "bad_code"})


def test_a_browser_with_games_brings_them_over_unless_there_are_too_many(app_client: TestClient):
    other = second_browser(app_client)
    for _ in range(3):
        app_client.post("/api/saves", headers=ORIGIN)
        other.post("/api/saves", headers=ORIGIN)
    code = app_client.post("/api/transfer-code", headers=ORIGIN).json()["code"]
    refused = other.post("/api/join", json={"code": code}, headers=ORIGIN)
    assert (refused.status_code, refused.json()) == (409, {"error": "join_refused"})
    assert len(other.get("/api/saves").json()["saves"]) == 3
    other.delete(f"/api/saves/{other.get('/api/saves').json()['saves'][0]['save_id']}", headers=ORIGIN)
    joined = other.post("/api/join", json={"code": code}, headers=ORIGIN)
    assert joined.json() == {"moved": 2}
    assert "set-cookie" not in joined.headers
    assert len(other.get("/api/saves").json()["saves"]) == 5
    assert len(app_client.get("/api/saves").json()["saves"]) == 5


def test_bad_requests_answer_json_errors(app_client: TestClient):
    assert app_client.post("/api/join", json={"code": "nope"}, headers=ORIGIN).json() == {"error": "bad_code"}
    assert app_client.post("/api/join", json={}, headers=ORIGIN).json() == {"error": "bad_request"}
    assert app_client.get("/api/saves/not-a-number").json() == {"error": "bad_request"}


def test_every_answer_is_unavailable_without_a_database(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    client = TestClient(create_app(), base_url="https://testserver")
    assert client.get("/api/saves").json() == {"saves": [], "max_saves": 5}
    down = client.post("/api/saves", headers=ORIGIN)
    assert (down.status_code, down.json(), down.headers["retry-after"]) == (503, {"error": "save_unavailable"}, "5")
    assert client.post("/api/join", json={"code": "ABCD-EFGH"}, headers=ORIGIN).status_code == 503
