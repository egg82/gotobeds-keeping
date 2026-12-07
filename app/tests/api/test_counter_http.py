"""Day one through HTTP: what the counter shows, the reply serve gives, the ledger, and the truth-free case table."""
from collections.abc import Callable

from fastapi.testclient import TestClient

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def start(make_client: Maker) -> tuple[TestClient, int]:
    client = make_client(1)
    return client, client.post("/api/saves", headers=W).json()["save_id"]


def send(client: TestClient, save_id: int, after: int, kind: str, payload: dict[str, object]):
    return client.post(f"/api/saves/{save_id}/commands", headers=W, json={"after": after, "kind": kind, "payload": payload})


def test_day_one_opens_on_bryonys_guided_diagnosis(make_client: Maker):
    client, save_id = start(make_client)
    state = client.get(f"/api/saves/{save_id}/state").json()
    counter = state["counter"]
    assert (counter["beat"], counter["kind"], counter["case"], counter["guided"], counter["trade"]) == (
        "bryony_gran_tired", "diagnosis", "bryony_gran_tired", True, None)
    assert [p["id"] for p in counter["who"]] == ["bryony"] and counter["who"][0]["name"]
    assert [ln["id"] for ln in counter["lines"]][-4:] == ["bryony_asks_for_gran", "bryony_yawns", "bryony_asks_again", "bryony_gran_sharp"]
    first = counter["lines"][0]
    assert first["speaker"]["kind"] in ("villager", "shop") and first["spans"]
    linked = [p for ln in counter["lines"] for s in ln["spans"] for p in s["points_at"]]
    assert linked and {p["kind"] for p in linked} <= {"feature", "condition", "remedy"}
    assert state["ledger"] == []


def test_serving_gives_the_reply_and_wilfs_trade_comes_that_night(make_client: Maker):
    client, save_id = start(make_client)
    served = send(client, save_id, 0, "serve", {"visit": "bryony_gran_tired", "condition": "gran_tired", "remedy": "tonic"})
    body = served.json()
    assert [ln["id"] for ln in body["said"]] == ["bryony_takes_tonic", "bryony_goes_served"] and body["meets"] == "request"
    assert body["state"]["counter"]["beat"] == "sleep_tea_label"
    counter = send(client, save_id, 1, "end_slot", {}).json()["state"]["counter"]  # nothing is owed, so the afternoon passes
    assert (counter["beat"], counter["kind"], counter["case"], counter["guided"]) == ("wilf_eels", "trade", None, None)
    trade = counter["trade"]
    assert [o["id"] for o in trade["offers"]] == ["cold_eel"] and [w["id"] for w in trade["wants"]] == ["reed_salve"]
    assert trade["hours"] == 1 and trade["offers"][0]["name"] and "icon" in trade["offers"][0]
    traded = send(client, save_id, 2, "trade", {"visit": "wilf_eels"}).json()
    assert traded["said"] == [] and traded["meets"] is None and traded["state"]["counter"]["beat"] == "salt_jar_empty"


def test_a_commission_left_open_is_on_the_ledger_with_its_due_day(make_client: Maker):
    client, save_id = start(make_client)
    body = send(client, save_id, 0, "next", {}).json()
    assert [ln["id"] for ln in body["said"]] == ["bryony_goes_left"] and body["meets"] is None
    (entry,) = body["state"]["ledger"]
    assert (entry["visit"], entry["villager"]["id"], entry["due"]["day"]) == ("bryony_gran_tired", "bryony", 13)
    assert entry["villager"]["name"] and {"month", "day_of_month", "weekday"} <= set(entry["due"]) and "year" not in entry["due"]
    served = send(client, save_id, 1, "serve", {"visit": "bryony_gran_tired", "condition": "gran_tired", "remedy": "tonic"}).json()
    assert served["meets"] == "request" and served["state"]["ledger"] == []


def test_the_case_table_shows_the_grimoire_and_not_the_truth(make_client: Maker):
    client, save_id = start(make_client)
    answer = client.get(f"/api/saves/{save_id}/cases/bryony_gran_tired")
    assert answer.status_code == 200
    case = answer.json()
    assert set(case) == {"id", "features", "conditions", "remedies", "dilemma"}
    assert [f["id"] for f in case["features"]] == ["gran_opinions", "bryony_yawning"]
    sleepless = next(c for c in case["conditions"] if c["id"] == "bryony_sleepless")
    assert sleepless["has"] == {"gran_opinions": "either", "bryony_yawning": "yes"}
    assert {r["id"]: r["treats"] for r in case["remedies"]} == {
        "tonic": ["gran_tired"], "cordial": ["gran_low"], "sleep_tea": ["bryony_sleepless"]}
    for item in (*case["conditions"], *case["remedies"]):
        assert not {"truth", "outcome", "real", "true"} & set(item)
    text = answer.text
    for secret in ("truth", "outcome", "gran_tonic", "gran_cordial", "bryony_sleep_tea"):
        assert secret not in text


def test_the_case_route_answers_404_for_an_unknown_case_and_a_stranger(make_client: Maker):
    client, save_id = start(make_client)
    assert client.get(f"/api/saves/{save_id}/cases/nobody").status_code == 404
    assert make_client(1).get(f"/api/saves/{save_id}/cases/bryony_gran_tired").status_code == 404
