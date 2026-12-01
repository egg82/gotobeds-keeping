"""The visit commands over HTTP: the app's world carries the shipped content, so day one's counter plays."""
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
    unmade = send(client, save_id, 0, "serve", {"visit": "bryony_gran_tired", "condition": "bryony_sleepless", "remedy": "sleep_tea"})
    assert (unmade.status_code, unmade.json()) == (422, {"error": "not_in_stock"})
    served = send(client, save_id, 0, "serve", {"visit": "bryony_gran_tired", "condition": "gran_tired", "remedy": "tonic"})
    assert served.status_code == 200 and served.json()["state"]["commands"] == 1


def test_the_next_beat_trades_and_a_wait_over_the_story_is_refused(make_client: Maker):
    client, save_id = start(make_client)
    assert send(client, save_id, 0, "trade", {"visit": "wilf_eels"}).json() == {"error": "not_here"}
    assert send(client, save_id, 0, "next", {}).status_code == 200
    traded = send(client, save_id, 1, "trade", {"visit": "wilf_eels"})
    assert traded.status_code == 200 and traded.json()["state"]["hours_left"] == 3
    assert send(client, save_id, 2, "next", {}).json() == {"error": "nothing_here"}
    due = client.get(f"/api/saves/{save_id}/wait-preview", params={"target": "nine_nights"})
    assert (due.status_code, due.json()) == (422, {"error": "played_day_between"})
