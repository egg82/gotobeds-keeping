"""The opening and the account book through HTTP: a new save shows the ledger to sign and the opening's lines, a later
save may skip them, and each villager arrives, coming in and greeting the shopkeeper, only the first time they come to
the counter; nothing opens beside them."""
from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from gotobeds_app.services import shipped
from tests.guided import FIRST

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def new_save(client: TestClient) -> int:
    return client.post("/api/saves", headers=W).json()["save_id"]


def send(client: TestClient, save_id: int, after: int, kind: str, payload: dict[str, object]):
    return client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": after, "kind": kind, "payload": payload})


def test_a_new_save_opens_on_the_ledger_and_the_command_after_signing_closes_it(make_client: Maker):
    client = make_client(1)
    save_id = new_save(client)
    opening = client.get(f"/api/saves/{save_id}/state").json()["opening"]
    assert opening["skippable"] is False
    assert opening["ebba"] and opening["label"]
    assert [ln["speaker"]["kind"] for ln in opening["lines"]] == ["shop"] * 5
    assert [ln["backdrop"] for ln in opening["lines"]] == ["counter", "counter", "window", "counter", "counter"]
    assert opening["news_from"] == 3
    assert opening["unwritten"] == ["9 March.", "10 March.", "11 March."]
    signed = send(client, save_id, 0, "name", {"name": "Ysolde", "gender": "she"}).json()["state"]
    assert signed["opening"] == opening, "the lines are read after signing, so a reload mid-lines draws them again"
    assert client.get(f"/api/saves/{save_id}/state").json()["opening"] == opening
    played = send(client, save_id, 1, "serve", FIRST_SERVE).json()["state"]
    assert played["opening"] is None


def test_a_later_save_in_the_same_browser_may_skip_the_opening(make_client: Maker):
    client = make_client(1)
    first = new_save(client)
    second = new_save(client)
    assert client.get(f"/api/saves/{first}/state").json()["opening"]["skippable"] is False
    assert client.get(f"/api/saves/{second}/state").json()["opening"]["skippable"] is True


FIRST_SERVE: dict[str, object] = {"visit": FIRST.visit, "condition": FIRST.condition, "remedy": FIRST.remedy}
PROMISE: dict[str, object] = {"visit": FIRST.visit, "condition": "bryony_sleepless", "remedy": "sleep_tea"}
ARRIVALS = {x for v in shipped().content.villagers for x in v.arrival}


def arrival(counter: dict[str, Any]) -> list[str]:
    """The arrival lines among those the counter reads."""
    return [ln["id"] for ln in counter["lines"] if ln["id"] in ARRIVALS]


def test_each_villager_arrives_on_their_first_visit_only(make_client: Maker):
    client = make_client(1)
    save_id = new_save(client)
    send(client, save_id, 0, "name", {"name": "Ysolde", "gender": "she"})
    counter = client.get(f"/api/saves/{save_id}/state").json()["counter"]
    assert counter["beat"] == "bryony_gran_tired" and "pages" not in counter
    assert [ln["id"] for ln in counter["lines"][:3]] == ["bryony_arrives", "bryony_greets", "bryony_asks_for_gran"]
    send(client, save_id, 1, "serve", PROMISE)
    send(client, save_id, 2, "end_slot", {})
    moved = send(client, save_id, 3, "end_slot", {}).json()["state"]  # Wilf comes on day one's night
    assert moved["counter"]["beat"] == "wilf_eels" and arrival(moved["counter"]) == ["wilf_arrives", "wilf_greets"]
    reloaded = client.get(f"/api/saves/{save_id}/state").json()["counter"]
    assert arrival(reloaded) == ["wilf_arrives", "wilf_greets"], "reloading mid-visit reads it again"
    made = send(client, save_id, 4, "wait", {"hours": 1})
    assert made.status_code == 200 and arrival(made.json()["state"]["counter"]) == ["wilf_arrives", "wilf_greets"]
    traded = send(client, save_id, 5, "trade", {"visit": "wilf_eels"}).json()["state"]
    assert traded["counter"]["beat"] == "salt_jar_empty" and arrival(traded["counter"]) == [], "met once, he never arrives again"
