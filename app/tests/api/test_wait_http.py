"""Days, closed slots and the wait over HTTP: the state view carries the day's calendar facts, the preview is read-only,
and a committed wait passes exactly the days the preview named."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed
from tests.api.test_make_http import Save

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def start(make_client: Maker) -> tuple[TestClient, int]:
    client = make_client(1)
    return client, client.post("/api/saves", headers=W).json()["save_id"]


def send(client: TestClient, save_id: int, after: int, kind: str, payload: dict[str, object]):
    return client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": after, "kind": kind, "payload": payload})


def test_the_preview_names_the_days_that_pass_and_changes_nothing(make_client: Maker):
    client, save_id = start(make_client)
    url = f"/api/saves/{save_id}/wait-preview"
    preview = client.get(url, params={"target": "carter"})
    assert preview.status_code == 200
    body = preview.json()
    assert (body["target"], [d["day"] for d in body["days"]], body["arrives"]["day"], body["due"]) == ("carter", [1], 2, [])
    assert body["days"][0]["feast"]["id"] == "candlemas"
    assert body["arrives"]["weekday"] == "tuesday" and body["arrives"]["village_names"] == ["Carter"]
    assert client.get(f"/api/saves/{save_id}/state").json()["commands"] == 0
    assert client.get(url, params={"target": "carter"}).json() == body


def test_a_committed_wait_passes_the_previewed_days(make_client: Maker):
    client, save_id = start(make_client)
    over_day_two = send(client, save_id, 0, "wait_for", {"target": "cobb"})
    assert (over_day_two.status_code, over_day_two.json()) == (422, {"error": "played_day_between"})
    assert send(client, save_id, 0, "wait_for", {"target": "carter"}).status_code == 200
    preview = client.get(f"/api/saves/{save_id}/wait-preview", params={"target": "cobb"}).json()
    done = send(client, save_id, 1, "wait_for", {"target": "cobb"})
    assert done.status_code == 200
    result = done.json()
    assert result["passed"] == preview["days"] and [d["day"] for d in result["passed"]] == [2, 3]
    state = result["state"]
    assert (state["day"], state["weekday"], state["slot"], state["village_names"], state["commands"]) == (4, "thursday", "morning", ["Cobb"], 2)
    assert client.get(f"/api/saves/{save_id}/state").json() == state


def test_other_commands_pass_no_days(make_client: Maker):
    client, save_id = start(make_client)
    assert send(client, save_id, 0, "end_slot", {}).json()["passed"] == []


def test_wait_refusals_are_422_with_their_codes_and_write_nothing(make_client: Maker):
    client, save_id = start(make_client)
    got = client.get(f"/api/saves/{save_id}/wait-preview", params={"target": "nobody"})
    assert (got.status_code, got.json()) == (422, {"error": "unknown_target"})
    sent = send(client, save_id, 0, "wait_for", {"target": "nobody"})
    assert (sent.status_code, sent.json()) == (422, {"error": "unknown_target"})
    assert send(client, save_id, 0, "wait_for", {"target": 3}).json() == {"error": "bad_payload"}
    assert client.get(f"/api/saves/{save_id}/state").json()["commands"] == 0


def test_the_nine_nights_are_open_nights_in_year_one(make_client: Maker):
    client, save_id = start(make_client)
    refused_wait = send(client, save_id, 0, "wait_for", {"target": "nine_nights"})
    assert (refused_wait.status_code, refused_wait.json()) == (422, {"error": "played_day_between"})
    save = Save.of(client, save_id)
    seed(save, lambda s: None if s.day >= 43 and s.slot is engine.Slot.NIGHT else engine.EndSlot())
    night = save.state()
    assert night["day"] == 43  # a night inside the nine nights is entered like any other
    assert (night["slot"], night["slot_closed"]) == ("night", False) and night["hours_left"] > 0
    assert save.send("wait", {"hours": 1}).status_code == 200


def test_a_front_room_wait_is_offered_with_the_counter_empty_and_says_its_vignette(make_client: Maker):
    client, save_id = start(make_client)
    first = client.get(f"/api/saves/{save_id}/state").json()
    assert first["counter"] is not None and first["idle"] is None, "nobody sits by the window while Bryony waits"
    empty = send(client, save_id, 0, "next", {}).json()["state"]
    assert empty["counter"] is None and empty["idle"] == {"hours": engine.IDLE_HOURS, "ends_slot": False}
    waited = send(client, save_id, 1, "wait", {"hours": empty["idle"]["hours"]}).json()
    assert waited["state"]["hours_left"] == empty["hours_left"] - engine.IDLE_HOURS and waited["passed"] == []
    [line] = waited["said"]
    assert line["speaker"]["kind"] == "shop" and line["id"].startswith("idle_")
