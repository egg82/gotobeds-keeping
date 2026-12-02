"""The visit commands over HTTP: the app's world carries the shipped content, so day one's counter plays. The counter and
the ledger say when a `decline` is accepted, and it is."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from tests.api.test_back_room_http import at_wat

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def start(make_client: Maker) -> tuple[TestClient, int]:
    client = make_client(1)
    return client, client.post("/api/saves", headers=W).json()["save_id"]


def send(client: TestClient, save_id: int, after: int, kind: str, payload: dict[str, object]):
    return client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": after, "kind": kind, "payload": payload})


def test_a_diagnosis_is_served_and_a_bad_pairing_is_refused_and_written_nowhere(make_client: Maker):
    client, save_id = start(make_client)
    fizzled = send(client, save_id, 0, "serve", {"visit": "bryony_gran_tired", "condition": "gran_tired", "remedy": "cordial"})
    assert (fizzled.status_code, fizzled.json()) == (422, {"error": "fizzled"})
    assert client.get(f"/api/saves/{save_id}/state").json()["commands"] == 0
    served = send(client, save_id, 0, "serve", {"visit": "bryony_gran_tired", "condition": "bryony_sleepless", "remedy": "sleep_tea"})
    assert served.status_code == 200 and served.json()["state"]["commands"] == 1


def test_the_next_beat_trades_and_a_wait_over_the_story_is_refused(make_client: Maker):
    client, save_id = start(make_client)
    assert send(client, save_id, 0, "trade", {"visit": "wilf_eels"}).json() == {"error": "not_here"}
    for n, kind in enumerate(("next", "end_slot", "end_slot")):
        assert send(client, save_id, n, kind, {}).status_code == 200
    traded = send(client, save_id, 3, "trade", {"visit": "wilf_eels"})
    assert traded.status_code == 200 and traded.json()["state"]["hours_left"] == 5
    assert send(client, save_id, 4, "next", {}).status_code == 200  # the empty salt jar
    assert send(client, save_id, 5, "next", {}).json() == {"error": "nothing_here"}
    due = client.get(f"/api/saves/{save_id}/wait-preview", params={"target": "nine_nights"})
    assert (due.status_code, due.json()) == (422, {"error": "played_day_between"})


def test_the_guided_first_hides_its_declines_but_the_engine_still_accepts_them_and_a_note_can_be_declined(make_client: Maker):
    client, save_id = start(make_client)
    state = client.get(f"/api/saves/{save_id}/state").json()
    assert (state["counter"]["beat"], state["counter"]["guided"]) == ("bryony_gran_tired", True)
    assert (state["counter"]["declinable"], state["counter"]["deferrable"]) == (False, False)  # the guided First offers neither
    let_go = send(client, save_id, 0, "next", {}).json()["state"]
    [note] = let_go["ledger"]
    assert (note["visit"], note["declinable"]) == ("bryony_gran_tired", True)
    assert let_go["counter"] is None or let_go["counter"]["declinable"] is False
    declined = send(client, save_id, 1, "decline", {"visit": "bryony_gran_tired"})
    assert declined.status_code == 200 and declined.json()["state"]["ledger"] == []
    again = client.post(f"/api/saves/{save_id}/commands", headers=W,
                        json={"after": 2, "kind": "decline", "payload": {"visit": "bryony_gran_tired"}})
    assert (again.status_code, again.json()) == (422, {"error": "not_here"})


def test_a_diagnosis_that_is_not_the_guided_first_offers_keeping_it_and_turning_it_down(make_client: Maker):
    counter = at_wat(make_client).state()["counter"]
    assert (counter["kind"], counter["guided"]) == ("diagnosis", False)
    assert (counter["declinable"], counter["deferrable"]) == (True, True)


def test_with_the_tea_made_for_the_shelf_the_wall_sets_one_aside_and_bryony_calls_back_next_slot(make_client: Maker):
    client, save_id = start(make_client)
    tea: dict[str, object] = {"visit": "bryony_gran_tired", "condition": "bryony_sleepless", "remedy": "sleep_tea"}
    assert send(client, save_id, 0, "serve", tea).status_code == 200
    label = client.get(f"/api/saves/{save_id}/state").json()["counter"]
    assert (label["beat"], label["owing"]) == ("sleep_tea_label", None), "the scene after her is no one's debt"
    assert send(client, save_id, 1, "next", {}).status_code == 200
    assert send(client, save_id, 2, "end_slot", {}).status_code == 200
    noon = client.get(f"/api/saves/{save_id}/state").json()
    assert noon["counter"] is None, "no tea set aside: nobody calls back"
    assert send(client, save_id, 3, "make", {"recipe": "sleep_tea"}).status_code == 200
    shelf = client.get(f"/api/saves/{save_id}/state").json()
    [note] = shelf["ledger"]
    assert (note["set_aside"], note["asidable"], note["calls_back"], shelf["slot_done"]) == (False, True, None, False)
    assert send(client, save_id, 4, "set_aside", {"visit": "bryony_gran_tired"}).status_code == 200
    aside = client.get(f"/api/saves/{save_id}/state").json()
    [note] = aside["ledger"]
    assert (note["set_aside"], note["calls_back"]["day"]["day"], note["calls_back"]["slot"]) == (True, 2, "morning")
    assert send(client, save_id, 5, "end_slot", {}).status_code == 200
    morning = client.get(f"/api/saves/{save_id}/state").json()
    while morning["slot"] != "morning":
        assert send(client, save_id, morning["commands"], "next" if morning["counter"] else "end_slot", {}).status_code == 200
        morning = client.get(f"/api/saves/{save_id}/state").json()
    assert morning["counter"]["beat"] == "bryony_back_for_tea"
    assert morning["counter"]["owing"] == {"visit": "bryony_gran_tired", "remedy": {"id": "sleep_tea", "name": "Sleep tea"},
                                           "set_aside": True, "asidable": False}
