"""The time previews over HTTP: read-only, the same as the commands that follow, and carrying what the page draws."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save
from tests.guided import FIRST

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def start(make_client: Maker) -> tuple[TestClient, int]:
    client = make_client(1)
    return client, client.post("/api/saves", headers=W).json()["save_id"]


PROMISE: dict[str, object] = {"visit": FIRST.visit, "condition": "bryony_sleepless", "remedy": "sleep_tea"}
"""Her sleep tea promised: she is served, and her commission stays open on the ledger."""


def send(client: TestClient, save_id: int, after: int, kind: str, payload: dict[str, object]):
    return client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": after, "kind": kind, "payload": payload})


def test_the_end_slot_preview_names_each_beat_ahead_with_its_effect_and_changes_nothing(make_client: Maker):
    client, save_id = start(make_client)
    url = f"/api/saves/{save_id}/end-slot-preview"
    body = client.get(url).json()
    ahead = [(a["beat"], a["kind"], a["effect"], [p["name"] for p in a["who"]]) for a in body["ahead"]]
    assert ahead[:2] == [("bryony_gran_tired", "diagnosis", "commission", ["Bryony Teale"]), ("sleep_tea_label", "scene", "unseen", [])]
    customer = shipped().content.customers
    assert len(ahead) == 4 and ahead[2][1:3] == ("diagnosis", "leaves") and customer is not None and ahead[2][0] in customer.visits
    assert ahead[3] == ("ebba_chair", "scene", "unseen", []), "her chair rides after the day's own beats"
    due = body["ahead"][0]["due"]
    assert (due["weekday"], due["day_of_month"], due["month"]) == ("saturday", 14, 2)
    assert (body["hours_unspent"], body["next_slot"], body["arrives"]["day"], body["lapses"]) == (4, "afternoon", 1, [])
    assert client.get(f"/api/saves/{save_id}/state").json()["commands"] == 0
    assert client.get(url).json() == body


def test_ending_the_slot_does_what_the_preview_said(make_client: Maker):
    client, save_id = start(make_client)
    assert send(client, save_id, 0, "serve", PROMISE).status_code == 200
    body = client.get(f"/api/saves/{save_id}/end-slot-preview").json()
    state = send(client, save_id, 1, "end_slot", {}).json()["state"]
    assert (state["slot"], state["day"], state["hours_left"]) == (body["next_slot"], body["arrives"]["day"], 4)
    assert [(o["visit"], o["due"]["day"]) for o in state["ledger"]] == [("bryony_gran_tired", 13)]
    after = client.get(f"/api/saves/{save_id}/end-slot-preview").json()
    assert (after["ahead"], after["next_slot"]) == ([], "night")


def test_the_night_preview_says_what_lapses_as_the_day_turns(make_client: Maker):
    client, save_id = start(make_client)
    save = Save.of(client, save_id)
    world = world_of(save)
    send(client, save_id, 0, "serve", PROMISE)
    save.log = 1
    seed(save, lambda s: None if s.day == 13 and s.slot is engine.Slot.NIGHT
         else engine.Next() if engine.counter(s, world) else engine.EndSlot())
    n = save.log
    body = client.get(f"/api/saves/{save_id}/end-slot-preview").json()
    # Everything lapses at dawn, so nothing is open and the night skips on to the next played day.
    assert body["next_slot"] == "morning" and [d["day"] for d in body["skipped"]] == list(range(14, body["arrives"]["day"]))
    assert body["arrives"]["day"] > 14
    assert [(v["villager"]["name"], v["due"]["weekday"]) for v in body["lapses"]] == [
        ("Bryony Teale", "saturday"), ("Wat Fenner", "saturday")]
    gone = send(client, save_id, n, "end_slot", {}).json()["state"]
    assert gone["ledger"] == []


def test_waitable_lists_every_feast_and_event_with_its_preview_or_refusal(make_client: Maker):
    client, save_id = start(make_client)
    url = f"/api/saves/{save_id}/waitable"
    items = client.get(url).json()["items"]
    assert [(w["id"], w["kind"]) for w in items][:2] == [("candlemas", "feast"), ("plough_monday", "feast")]
    by_id = {w["id"]: w for w in items}
    assert by_id["carter"]["name"] == "The carter" and by_id["carter"]["refused"] is None
    assert by_id["carter"]["arrives"] == client.get(f"/api/saves/{save_id}/wait-preview", params={"target": "carter"}).json()["arrives"]
    assert (by_id["cobb"]["arrives"], by_id["cobb"]["refused"]) == (None, "played_day_between")
    assert all("preview" not in w for w in items)
    assert client.get(f"/api/saves/{save_id}/state").json()["commands"] == 0
    assert send(client, save_id, 0, "wait_for", {"target": "carter"}).json() == {"error": "guided_open"}
    assert send(client, save_id, 0, "serve", PROMISE).status_code == 200
    assert send(client, save_id, 1, "wait_for", {"target": "cobb"}).json() == {"error": "played_day_between"}
    assert send(client, save_id, 1, "wait_for", {"target": "carter"}).status_code == 200


def test_the_previews_need_a_save_of_the_callers(make_client: Maker):
    client, save_id = start(make_client)
    other = make_client(2)
    for path in ("end-slot-preview", "waitable"):
        assert client.get(f"/api/saves/{save_id + 99}/{path}").status_code == 404
        assert other.get(f"/api/saves/{save_id}/{path}").status_code == 404
