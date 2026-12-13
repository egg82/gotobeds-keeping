"""Days, closed slots and the wait over HTTP: the state view carries the day's calendar facts, the preview is read-only,
and a committed wait passes exactly the days the preview named. Also the front room: a done slot closes on its vignette
and ending it lands where its preview says, and `find_clue` records a shelf's clue."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed
from tests.api.test_make_http import Save
from tests.guided import FIRST

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def start(make_client: Maker) -> tuple[TestClient, int]:
    client = make_client(1)
    return client, client.post("/api/saves", headers=W).json()["save_id"]


def start_past_first(make_client: Maker) -> tuple[TestClient, int]:
    """A save with the guided First served (the engine holds the day until she is), one command in the log."""
    client, save_id = start(make_client)
    done = send(client, save_id, 0, "serve", {"visit": FIRST.visit, "condition": FIRST.condition, "remedy": FIRST.remedy})
    assert done.status_code == 200
    return client, save_id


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
    client, save_id = start_past_first(make_client)
    over_day_two = send(client, save_id, 1, "wait_for", {"target": "cobb"})
    assert (over_day_two.status_code, over_day_two.json()) == (422, {"error": "played_day_between"})
    assert send(client, save_id, 1, "wait_for", {"target": "carter"}).status_code == 200
    preview = client.get(f"/api/saves/{save_id}/wait-preview", params={"target": "cobb"}).json()
    done = send(client, save_id, 2, "wait_for", {"target": "cobb"})
    assert done.status_code == 200
    result = done.json()
    assert result["passed"] == preview["days"] and [d["day"] for d in result["passed"]] == [2, 3]
    state = result["state"]
    assert (state["day"], state["weekday"], state["slot"], state["village_names"], state["commands"]) == (4, "thursday", "morning", ["Inspector"], 3)
    assert client.get(f"/api/saves/{save_id}/state").json() == state


def test_other_commands_pass_no_days(make_client: Maker):
    client, save_id = start_past_first(make_client)
    assert send(client, save_id, 1, "end_slot", {}).json()["passed"] == []


def test_wait_refusals_are_422_with_their_codes_and_write_nothing(make_client: Maker):
    client, save_id = start_past_first(make_client)
    got = client.get(f"/api/saves/{save_id}/wait-preview", params={"target": "nobody"})
    assert (got.status_code, got.json()) == (422, {"error": "unknown_target"})
    sent = send(client, save_id, 1, "wait_for", {"target": "nobody"})
    assert (sent.status_code, sent.json()) == (422, {"error": "unknown_target"})
    assert send(client, save_id, 1, "wait_for", {"target": 3}).json() == {"error": "bad_payload"}
    assert client.get(f"/api/saves/{save_id}/state").json()["commands"] == 1


def test_the_nine_nights_are_open_nights_in_year_one(make_client: Maker):
    client, save_id = start_past_first(make_client)
    refused_wait = send(client, save_id, 1, "wait_for", {"target": "nine_nights"})
    assert (refused_wait.status_code, refused_wait.json()) == (422, {"error": "played_day_between"})
    save = Save.of(client, save_id)
    save.log = 1
    seed(save, lambda s: None if s.day >= 43 and s.slot is engine.Slot.NIGHT else engine.EndSlot())
    night = save.state()
    assert night["day"] == 43  # a night inside the nine nights is entered like any other
    assert (night["slot"], night["slot_closed"]) == ("night", False) and night["hours_left"] > 0
    assert save.send("wait", {"hours": 1}).status_code == 200


def test_a_done_slot_closes_on_its_vignette_and_ending_it_lands_where_its_preview_says(make_client: Maker):
    client, save_id = start(make_client)
    first = client.get(f"/api/saves/{save_id}/state").json()
    assert (first["slot_done"], first["closing"]) == (False, None), "a slot is never done while Bryony waits"
    assert client.get(f"/api/saves/{save_id}/end-slot-preview").json()["lets_go"] is True, "ending it lets her go"
    served = send(client, save_id, 0, "serve", {"visit": "bryony_gran_tired", "condition": "gran_tired", "remedy": "tonic"})
    label = served.json()["state"]
    assert label["counter"]["beat"] == "sleep_tea_label" and label["slot_done"] is False, "nor while Ebba's label is read"
    customer = send(client, save_id, 1, "next", {}).json()["state"]
    assert customer["counter"]["kind"] == "diagnosis" and customer["slot_done"] is False, "nor while the day's customer waits"
    chair = send(client, save_id, 2, "next", {}).json()["state"]
    assert chair["counter"]["beat"] == "ebba_chair" and chair["slot_done"] is False, "nor while her chair is read"
    done = send(client, save_id, 3, "next", {}).json()["state"]
    assert (done["counter"], done["ledger"], done["slot_done"], done["offered_wait"]) == (None, [], True, None)
    line = done["closing"]
    assert line["speaker"]["kind"] == "shop" and line["id"].startswith("idle_")
    shown = client.get(f"/api/saves/{save_id}/end-slot-preview").json()
    assert shown["lets_go"] is False, "nothing to lose, so the page ends it without asking"
    ended = send(client, save_id, 4, "end_slot", {}).json()
    assert (ended["state"]["slot"], ended["state"]["day"]) == (shown["next_slot"], shown["arrives"]["day"])
    assert ended["said"] == [] and ended["passed"] == shown["skipped"], "the vignette was the slot's last line, not said again"


def test_find_clue_records_the_clue_once_and_refuses_what_has_none(make_client: Maker):
    save = Save(make_client)
    assert [(s["id"], s["found"]) for s in save.state()["shelves"]] == [("front", False), ("ebba", False)]
    assert save.send("find_clue", {"shelf": "front"}).json() == {"error": "no_clue"}
    assert save.send("find_clue", {"shelf": "nowhere"}).json() == {"error": "unknown_shelf"}
    first = save.send("find_clue", {"shelf": "ebba"}).json()["state"]
    again = save.send("find_clue", {"shelf": "ebba"}).json()["state"]
    assert [(s["id"], s["found"]) for s in again["shelves"]] == [("front", False), ("ebba", True)]
    assert (again["slot"], again["hours_left"]) == (first["slot"], first["hours_left"])
    grimoire = save.client.get(f"/api/saves/{save.id}/grimoire").json()
    entries = [e["id"] for p in grimoire["customers"] for e in p["entries"]]
    assert entries.count("ebba_mark_stuck") == 1
