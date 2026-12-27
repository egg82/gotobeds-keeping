"""Wat's visit over HTTP: the state shows the wall, the night's work, each patron's trust and the years spent, the
`thread` command does the owed renewal at night, and a threading case is served without its answer."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
VISIT = "wat_kit_renewal"


def at_wat(make_client: Maker) -> Save:
    save = Save(make_client)
    world = world_of(save)
    seed(save, lambda s: None if engine.counter(s, world) == VISIT else engine.EndSlot())
    return save


def test_renewing_kits_keeping_is_offered_at_night_and_threading_it_pays_and_says_so(make_client: Maker) -> None:
    save = at_wat(make_client)
    sent = save.send("serve", {"visit": VISIT, "condition": "keeping_slack", "remedy": "renew"}).json()
    assert [line["id"] for line in sent["said"]] == ["wat_leaves_ring"] and sent["meets"] is None
    state = sent["state"]
    [ring] = state["wall"]
    assert (ring["ring"], ring["name"], ring["asked_by"]["id"], ring["is_due"]) == ("kit", "Kit's keeping", "wat", False)
    assert (ring["due"]["month"], ring["due"]["day_of_month"]) == (9, 29) and ring["kept"] is None
    [owed] = [e for e in state["ledger"] if e["visit"] == VISIT]
    assert (owed["works"], owed["owes"]) == ("kit", None)
    [work] = state["night_work"]
    assert (work["visit"], work["threading"], work["years"], work["workable"]) == (VISIT, "kit_keeping", 3, False)
    while save.state()["slot"] != "night":
        save.send("end_slot")
    assert save.state()["night_work"][0]["workable"] is True
    slack = save.send("thread", {"visit": VISIT, "charms": ["tooth", "bit", "grass", "feather"]})
    assert (slack.status_code, slack.json()) == (422, {"error": "slack"})
    tied = save.send("thread", {"visit": VISIT, "charms": ["tooth", "bit", "feather", "grass"]}).json()
    assert [line["id"] for line in tied["said"]] == ["kit_ring_tied", "years_mark_first"] and tied["meets"] == "request"
    after = tied["state"]
    assert (after["costs"]["years_spent"], after["costs"]["next_keeping_years"], after["night_work"]) == (3, 4, [])
    assert dict((t["patron"]["id"], t["trust"]) for t in after["trust"])["wat"] == 1
    assert after["wall"] == state["wall"]
    assert "years_mark_first" not in [line["id"] for line in save.send("end_slot").json()["said"]], "the band line plays once"


def test_a_threading_case_is_served_for_the_page_without_its_answer(make_client: Maker) -> None:
    client = Save(make_client).client
    answers = {"kit_keeping": "kit_kept", "wilf_sprain": "wilf_sprain_tied", "wilf_warts": "wilf_warts_", "cottage_keeping": "cottage_kept_latch"}
    for case, outcome in answers.items():
        body = client.get(f"/api/threadings/{case}").json()
        assert body["charms"] and outcome not in str(body), case
    assert client.get("/api/threadings/nothing").status_code == 404


def test_staying_up_is_priced_before_it_is_chosen_and_then_does_what_it_said(make_client: Maker) -> None:
    save = at_wat(make_client)
    assert save.state()["stay_up"] is None
    save.send("serve", {"visit": VISIT, "condition": "keeping_slack", "remedy": "renew"})
    while save.state()["slot"] != "night":
        save.send("end_slot")
    before = save.state()
    offer = before["stay_up"]
    assert (offer["hours"], offer["workable"], offer["sleeps"]["day"]) == (6, True, before["day"] + 1)
    after = save.send("stay_up", {}).json()["state"]
    assert after["hours_left"] == before["hours_left"] + offer["hours"] and after["costs"]["mornings_slept"] == 1
    assert after["stay_up"]["workable"] is False
    assert save.send("stay_up", {}).json() == {"error": "already_asleep"}
    morning = save.send("end_slot").json()["state"]
    assert (morning["day"], morning["slot"]) == (before["day"] + 1, "night") and morning["costs"]["sleep_band"] == 1
