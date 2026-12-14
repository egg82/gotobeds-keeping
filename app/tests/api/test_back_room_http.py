"""Wat's visit over HTTP: the state shows the wall, the night's work, each patron's trust and the years spent, the
`thread` command does the owed renewal at night, and a threading case is served without its answer."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import W, Save

Maker = Callable[[int], TestClient]
VISIT = "wat_kit_renewal"


def at_wat(make_client: Maker) -> Save:
    save = Save(make_client)
    world = world_of(save)
    seed(save, lambda s: None if engine.counter(s, world) == VISIT else engine.EndSlot())
    return save


def test_a_new_game_has_a_bare_wall_no_years_and_no_trust_moved(make_client: Maker) -> None:
    state = Save(make_client).state()
    assert (state["wall"], state["night_work"]) == ([], [])
    costs = dict(state["costs"])
    jar = costs.pop("blank_line")
    assert "".join(span["text"] for span in jar["spans"]) == "The label on this jar is blank. You can't think what it held."
    assert costs == {"years_spent": 0, "next_keeping_years": 3, "years_limit": 45, "takes_last_years": False,
                              "years_after_next": 3, "room_after_next": None,
                              "mornings_slept": 0, "sleep_band": 0, "memories_spent": 0, "next_memory": None,
                              "forgot_ebba": False, "kept_label": None}
    assert state["release_work"] == [] and state["stay_up"] is None
    assert [(t["patron"]["id"], t["trust"]) for t in state["trust"]] == [("bryony", 0), ("wat", 0), ("lettice", 0), ("abner", 0)]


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
    body = client.get("/api/threadings/kit_keeping").json()
    assert (body["places"], body["goal"], [c["id"] for c in body["charms"]]) == (4, "kit", ["tooth", "bit", "grass", "feather"])
    assert [s["act"] for s in body["guide"]] == ["place", "place", "place", "place", "commit"] and body["done"]
    assert "kit_kept" not in str(body) and body["holds"] == ["fast"] and body["everyday"] is False
    knot = client.get("/api/threadings/wilf_sprain").json()
    assert knot["everyday"] is True and "wilf_sprain_tied" not in str(knot), "a knot is served the same way, marked everyday"
    assert (body["thread"], knot["thread"]) == (None, "#524d46"), "Wilf's stocking wool is the one case with a thread colour"
    warts = client.get("/api/threadings/wilf_warts").json()
    assert warts["thread"] is None and "wilf_warts_tied" not in str(warts) and "wilf_warts_loose" not in str(warts)
    lines = {c: client.get(f"/api/threadings/{c}").json()["goal_line"] for c in ("kit_keeping", "wilf_sprain", "hob_sprain", "agnes_wart", "wilf_warts")}
    assert lines == {"kit_keeping": None, "wilf_sprain": None,
                     "hob_sprain": "Hold Hob's sprain in the thread, and root it so it stays put through the haysel.",
                     "agnes_wart": "Hold Agnes's wart in the thread, and root it so it stays buried with it.",
                     "wilf_warts": "Hold Wilf's warts in the thread, and root them so they stay buried with it."}, \
        "each unguided knot's goal line names the better, rooted tie"
    cottage = client.get("/api/threadings/cottage_keeping").json()
    assert (body["side"], cottage["side"]) == (None, "latch") and "cottage_kept_latch" not in str(cottage), \
        "a side effect names its subject, never the outcome it leads to"
    assert client.get("/api/threadings/nothing").status_code == 404
    assert client.post("/api/threadings/kit_keeping", headers=W).status_code == 405


def test_bryony_asking_offers_the_cut_in_and_either_pick_owes_grans_keeping(make_client: Maker) -> None:
    save = Save(make_client)
    world = world_of(save)
    seed(save, lambda s: None if engine.counter(s, world) == "bryony_keep_gran" else engine.EndSlot())
    counter = save.state()["counter"]
    assert counter["kind"] == "ask" and counter["case"] is None and counter["trade"] is None
    assert counter["picks"] == [{"pick": "bryony_asked", "name": "Let her finish", "daylight": None, "blanks": None, "needs": []},
                                {"pick": "you_asked", "name": "Ask for it yourself", "daylight": None, "blanks": None, "needs": []}]
    refused = save.send("choose", {"visit": "bryony_keep_gran", "pick": "nobody"})
    assert (refused.status_code, refused.json()) == (422, {"error": "unknown_pick"})
    sent = save.send("choose", {"visit": "bryony_keep_gran", "pick": "you_asked"}).json()
    assert [line["id"] for line in sent["said"]] == ["you_ask_keep_gran", "bryony_not_finished"] and sent["meets"] is None
    assert [(w["ring"], w["years"]) for w in sent["state"]["night_work"]] == [("gran", 3)]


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
