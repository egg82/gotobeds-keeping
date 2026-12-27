"""The visit commands over HTTP, on the shipped day one: a refused serve is written nowhere, and the ledger's call-back
date is the one the asker keeps."""
from collections.abc import Callable

from fastapi.testclient import TestClient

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
                                           "set_aside": True, "asidable": False, "last_chance": False}
