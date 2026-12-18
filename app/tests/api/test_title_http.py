"""What the title screen needs over HTTP: each save's number and in-game date, a join preview, the code limit and
deleting a last save. The services' own behaviour is the contract suites'."""
from fastapi.testclient import TestClient

from gotobeds_app.accounts.interface import CODES_PER_ACCOUNT, GUESSES_PER_CLIENT
from tests.api.test_saves_http import ORIGIN, second_browser
from tests.guided import FIRST

SUMMARY_KEYS = {"day", "weekday", "day_of_month", "month", "feast", "village_names", "ended"}


def start(client: TestClient) -> dict[str, object]:
    return client.post("/api/saves", headers=ORIGIN).json()


def end_slots(client: TestClient, save_id: object, times: int) -> None:
    """Serves the guided First (the day waits on her), then ends the slot `times` times."""
    first = client.post(f"/api/saves/{save_id}/commands", headers=ORIGIN, json={
        "after": 0, "kind": "serve", "payload": {"visit": FIRST.visit, "condition": FIRST.condition, "remedy": FIRST.remedy}})
    assert first.status_code == 200
    for after in range(1, times + 1):
        done = client.post(f"/api/saves/{save_id}/commands", headers=ORIGIN,
                           json={"after": after, "kind": "end_slot", "payload": {}})
        assert done.status_code == 200


def test_a_saves_summary_is_its_state_s_date_and_moves_as_the_log_does(app_client: TestClient):
    first = start(app_client)
    summary: dict[str, object] = first["summary"]  # pyright: ignore[reportAssignmentType] -- the body is untyped JSON
    assert set(summary) == SUMMARY_KEYS
    end_slots(app_client, first["save_id"], 12)
    listed = app_client.get("/api/saves").json()["saves"][0]
    state = app_client.get(f"/api/saves/{first['save_id']}/state").json()
    assert listed["summary"] == {**{k: state[k] for k in SUMMARY_KEYS - {"ended"}}, "ended": None}
    assert listed["summary"]["day"] > summary["day"]
    assert app_client.get(f"/api/saves/{first['save_id']}").json() == listed


def test_numbers_run_from_one_and_survive_a_delete(app_client: TestClient):
    ids = [start(app_client)["save_id"] for _ in range(3)]
    app_client.delete(f"/api/saves/{ids[0]}", headers=ORIGIN)
    assert [s["number"] for s in app_client.get("/api/saves").json()["saves"]] == [2, 3]
    assert start(app_client)["number"] == 4


def test_the_last_save_can_be_deleted_and_the_account_carries_on(app_client: TestClient):
    only = start(app_client)
    assert app_client.delete(f"/api/saves/{only['save_id']}", headers=ORIGIN).status_code == 204
    assert app_client.get("/api/saves").json() == {"saves": [], "max_saves": 5}
    assert app_client.get("/api/me").json() == {"account": True}
    assert start(app_client)["number"] == 2


def test_a_preview_says_what_would_move_and_leaves_the_code_working(app_client: TestClient):
    start(app_client)
    start(app_client)
    code = app_client.post("/api/transfer-code", headers=ORIGIN).json()["code"]
    other = second_browser(app_client)
    mine = start(other)
    seen = other.post("/api/join-preview", json={"code": code}, headers=ORIGIN)
    assert seen.status_code == 200
    body = seen.json()
    assert (len(body["here"]), len(body["there"]), body["max_saves"], body["same_account"]) == (1, 2, 5, False)
    assert body["here"][0]["save_id"] == mine["save_id"] and body["here"][0]["summary"]["weekday"]
    assert len(other.get("/api/saves").json()["saves"]) == 1
    assert other.post("/api/join", json={"code": code}, headers=ORIGIN).json() == {"moved": 1}


def test_a_preview_without_a_session_and_from_inside_the_account(app_client: TestClient):
    start(app_client)
    code = app_client.post("/api/transfer-code", headers=ORIGIN).json()["code"]
    fresh = second_browser(app_client).post("/api/join-preview", json={"code": code}, headers=ORIGIN).json()
    assert (fresh["here"], len(fresh["there"]), fresh["same_account"]) == ([], 1, False)
    inside = app_client.post("/api/join-preview", json={"code": code}, headers=ORIGIN).json()
    assert (inside["here"], len(inside["there"]), inside["same_account"]) == ([], 1, True)


def test_a_preview_refuses_as_a_join_does(app_client: TestClient):
    other = second_browser(app_client)
    for _ in range(3):
        start(app_client)
        start(other)
    code = app_client.post("/api/transfer-code", headers=ORIGIN).json()["code"]
    over = other.post("/api/join-preview", json={"code": code}, headers=ORIGIN)
    assert (over.status_code, over.json()) == (409, {"error": "join_refused"})
    bad = other.post("/api/join-preview", json={"code": "ZZZZ-ZZZZ"}, headers=ORIGIN)
    assert (bad.status_code, bad.json()) == (400, {"error": "bad_code"})
    assert other.post("/api/join-preview", json={}, headers=ORIGIN).json() == {"error": "bad_request"}


def test_previews_are_code_guesses_and_past_the_limit_even_a_right_code_is_429(app_client: TestClient):
    start(app_client)
    code = app_client.post("/api/transfer-code", headers=ORIGIN).json()["code"]
    other = second_browser(app_client)
    for _ in range(GUESSES_PER_CLIENT):
        assert other.post("/api/join-preview", json={"code": "ZZZZ-ZZZZ"}, headers=ORIGIN).status_code == 400
    limited = other.post("/api/join-preview", json={"code": code}, headers=ORIGIN)
    assert (limited.status_code, limited.json()) == (429, {"error": "rate_limited"})
    assert int(limited.headers["retry-after"]) >= 1


def test_making_codes_is_limited_per_account_and_a_new_code_ends_the_old(app_client: TestClient):
    start(app_client)
    first = app_client.post("/api/transfer-code", headers=ORIGIN).json()["code"]
    codes = [app_client.post("/api/transfer-code", headers=ORIGIN).json()["code"] for _ in range(CODES_PER_ACCOUNT - 1)]
    limited = app_client.post("/api/transfer-code", headers=ORIGIN)
    assert (limited.status_code, limited.json()) == (429, {"error": "rate_limited"})
    assert int(limited.headers["retry-after"]) >= 1
    assert second_browser(app_client).post("/api/join", json={"code": first}, headers=ORIGIN).status_code == 400
    assert second_browser(app_client).post("/api/join", json={"code": codes[-1]}, headers=ORIGIN).status_code == 200
