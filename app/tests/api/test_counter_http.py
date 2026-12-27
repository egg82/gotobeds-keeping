"""The case table over HTTP: it carries no answer, and only the save's own account reads it."""
from collections.abc import Callable

from fastapi.testclient import TestClient

W = {"Origin": "https://testserver"}
Maker = Callable[[int], TestClient]


def start(make_client: Maker) -> tuple[TestClient, int]:
    client = make_client(1)
    return client, client.post("/api/saves", headers=W).json()["save_id"]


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
