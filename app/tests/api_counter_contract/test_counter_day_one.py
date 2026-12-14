"""Day one's counter: Bryony's guided diagnosis in the morning and Ebba's label straight after it, Wilf's trade and the
empty salt jar at night."""
from typing import Any

from gotobeds_app import engine

from .play import CASE, SERVE, Maker, Play, customer_visits, start

BRYONY = {"id": "bryony", "name": "Bryony Teale", "called": "Bryony", "portrait": "bryony"}
WILF = {"id": "wilf", "name": "Wilf Saberton", "called": "Wilf", "portrait": "wilf"}
BRYONY_NOTE = "Bryony, for the cuts on her hands. She won't ask till they're bad, so don't let Wilf have the last of it."


def test_a_new_save_opens_on_bryonys_guided_diagnosis(make_client: Maker):
    counter = start(make_client).state().json()["counter"]
    assert (counter["beat"], counter["kind"], counter["case"], counter["guided"], counter["trade"]) == (
        CASE, "diagnosis", CASE, True, None)
    assert counter["who"] == [BRYONY]


def test_she_arrives_and_greets_you_before_her_lines_come_in_order_with_the_yawn_in_the_shops_voice(make_client: Maker):
    lines = start(make_client).state().json()["counter"]["lines"]
    assert [line["id"] for line in lines] == [
        "bryony_arrives", "bryony_greets", "bryony_asks_for_gran", "bryony_yawns", "bryony_asks_again", "bryony_gran_sharp"]
    assert [line["speaker"]["kind"] for line in lines] == ["shop", "villager", "villager", "shop", "villager", "villager"]
    assert [line["mood"] for line in lines] == ["neutral", "neutral", "sheepish", "neutral", "sheepish", "neutral"]
    assert (lines[0]["backdrop"], lines[0]["figures"]) == (None, []), "an arrival plays like any talk line, with no picture"


def test_the_spans_of_a_line_rebuild_its_text_and_say_what_each_points_at(make_client: Maker):
    _, _, first, yawn, again, second = start(make_client).state().json()["counter"]["lines"]
    assert [("".join(span["text"] for span in line["spans"])) for line in (first, yawn, again)] == [
        "Have you got something for Gran? She's getting...", "Bryony yawns behind her hand, halfway through the word.", "Sorry. She's getting tired."]
    pointing = {span["text"]: (span["points_at"], span["cue"]) for span in [*first["spans"], *yawn["spans"], *again["spans"]]}
    assert pointing["for Gran"] == ([{"kind": "condition", "id": "gran_tired"}, {"kind": "condition", "id": "gran_low"}], None)
    assert pointing["yawns behind her hand"] == ([{"kind": "feature", "id": "bryony_yawning"}], "yawn")
    assert pointing["getting tired"] == ([{"kind": "condition", "id": "gran_tired"}], None)
    assert pointing["Have you got something "] == ([], None)
    assert [(span["text"], span["points_at"]) for span in second["spans"] if span["points_at"]] == [
        ("still got an opinion on everything", [{"kind": "feature", "id": "gran_opinions"}])]


def night(make_client: Maker) -> Play:
    """A save at day one's night: Bryony served a tonic (nothing owed) and the label read. The morning then ends, and the
    afternoon passes on its own: nothing open is owed anything it could make."""
    play = start(make_client)
    play.send("serve", SERVE)
    play.send("next")
    play.send("end_slot")
    return play


def test_the_night_brings_wilfs_trade_with_what_he_offers_wants_and_costs(make_client: Maker):
    state = night(make_client).state().json()
    counter = state["counter"]
    assert (state["slot"], counter["beat"], counter["kind"], counter["case"], counter["guided"]) == (
        "night", "wilf_eels", "trade", None, None)
    assert counter["who"] == [WILF]
    assert [line["id"] for line in counter["lines"]] == ["wilf_arrives", "wilf_greets", "wilf_eels_on_step", "wilf_eels_cold", "wilf_wants_salve"]
    assert [line["speaker"].get("id") for line in counter["lines"]] == [None, "wilf", "wilf", "wilf", "wilf"]
    assert [s["text"] for s in counter["lines"][2]["spans"]] == ["I've got you some eels, ", "Ebba's one", ". The pail's out on the step."]
    assert counter["trade"] == {"offers": [{"id": "cold_eel", "name": "Eel", "icon": "fish"}],
                                "wants": [{"id": "reed_salve", "name": "Salve for reed cuts"}],
                                "hours": engine.TRADE_HOURS, "takeable": True, "settles": False,
                                "holdings": [
                                    {"id": "cold_eel", "name": "Eel", "kind": "ingredient", "held_now": 0, "held_after": 1, "used_in": [],
                                     "label": None, "no_more": False, "ebba_notes": [], "owed": []},
                                    {"id": "reed_salve", "name": "Salve for reed cuts", "kind": "remedy", "held_now": 1, "held_after": 0,
                                     "used_in": [], "label": "For reed cuts on the hands.", "no_more": True,
                                     "ebba_notes": [BRYONY_NOTE], "owed": []}]}
    assert state["offered_wait"] is None


def test_trading_with_wilf_brings_the_empty_salt_jar_and_the_wait_for_the_cart_comes_after_he_goes(make_client: Maker):
    play = night(make_client)
    traded = play.send("trade", {"visit": "wilf_eels"}).json()["state"]
    assert (traded["counter"]["beat"], traded["counter"]["who"]) == ("salt_jar_empty", [WILF])
    assert traded["offered_wait"] is None, "a visit never offers a wait"
    gone = play.send("next").json()
    assert [line["id"] for line in gone["said"]] == ["wilf_leaves_pail"]
    settled = gone["state"]
    assert settled["counter"] is None and settled["slot_done"] is True
    offered = settled["offered_wait"]
    assert (offered["id"], offered["name"], offered["preview"]["arrives"]["day"]) == ("carter", "The carter", 2)
    assert play.state().json() == settled


def test_the_salt_jar_puts_a_want_on_the_wall_and_the_wait_comes_from_it_alone(make_client: Maker):
    play = night(make_client)
    traded = play.send("trade", {"visit": "wilf_eels"}).json()["state"]
    assert traded["wants"] == [], "the want goes up as the scene is seen"
    settled = play.send("next").json()["state"]
    assert (settled["counter"], settled["ledger"]) == (None, [])
    [want] = settled["wants"]
    assert (want["scene"], want["recipe"], want["event"], want["event_name"]) == ("salt_jar_empty", "salt_eel", "carter", "The carter")
    assert want["line"]["spans"][0]["text"] == "You need salt for the eels." and want["arrives"]["weekday"] == "tuesday"
    assert settled["offered_wait"]["id"] == "carter", "nothing else is open: the want alone offers the wait"
    assert (settled["slot_done"], settled["closing"]) == (True, None), "a want holds no slot; no vignette at night"
    tuesday = play.send("end_slot").json()["state"]
    assert (tuesday["day"], tuesday["wants"][0]["arrives"]["day"]) == (2, 2), "on the carter's day it comes today"
    gone = play.send("decline", {"visit": "salt_jar_empty"}).json()["state"]
    assert (gone["wants"], gone["offered_wait"]) == ([], None), "turned down from its note, and the wait goes with it"


def test_once_bryony_goes_ebbas_label_is_at_the_counter_guiding_the_making_and_the_slot_is_not_done(make_client: Maker):
    play = start(make_client)
    state = play.send("serve", SERVE).json()["state"]
    assert (state["slot"], state["counter"]["beat"], state["counter"]["kind"]) == ("morning", "sleep_tea_label", "scene")
    assert (state["counter"]["who"], state["counter"]["guides_make"]) == ([], "sleep_tea")
    assert [r["id"] for r in state["recipes"]] == ["sleep_tea"]
    assert (state["slot_done"], state["closing"], state["offered_wait"]) == (False, None, None)


def test_the_counter_in_a_command_result_is_the_one_the_state_route_gives(make_client: Maker):
    play = start(make_client)
    play.past_first()
    for kind, payload in [("next", {}), ("end_slot", {}), ("trade", {"visit": "wilf_eels"})]:
        assert play.send(kind, payload).json()["state"] == play.state().json()


def test_ending_the_morning_over_her_is_refused_and_once_she_is_served_brings_the_night_with_no_one_back_for_tea(make_client: Maker):
    play = start(make_client)
    refused = play.send("end_slot")
    assert (refused.status_code, refused.json()) == (422, {"error": "guided_open"})
    play.past_first()
    play.send("end_slot")
    state = play.state().json()
    assert (state["day"], state["slot"], state["counter"]["beat"]) == (1, "night", "wilf_eels")


def test_the_guided_route_shows_no_line_twice(make_client: Maker):
    """What the page reads along Bryony's visit, the serve, the label, the make for her, and her return for it: a command's
    replies, and a beat's lines each time the beat at the counter changes (the API serves them again while it stays)."""
    play, read, at = start(make_client), list[str](), None

    def take(said: list[dict[str, str]], state: dict[str, Any]) -> None:
        nonlocal at
        read.extend(line["id"] for line in said)
        counter = state["counter"]
        beat = None if counter is None else counter["beat"]
        if counter is not None and beat != at:
            read.extend(line["id"] for line in counter["lines"])
        at = beat

    take([], play.state().json())
    for kind, payload in [("serve", {"visit": CASE, "condition": "bryony_sleepless", "remedy": "sleep_tea"}),
                          ("make", {"recipe": "sleep_tea", "aside": CASE}), ("next", {}), ("end_slot", {}), ("next", {})]:
        sent = play.send(kind, payload).json()
        take(sent["said"], sent["state"])
    assert {"sleep_tea_label", "bryony_back_on_step", "bryony_takes_sleep_tea"} <= set(read)
    assert len(read) == len(set(read))


def test_the_guided_day_plays_to_evening_and_no_guided_step_is_passed_by_a_done_slot(make_client: Maker):
    """#349's point 5 with the tea made for Bryony: every guided step keeps its slot, and only once the tea is made and
    set aside for her does the morning close on its vignette. The guided First's hand-over is her call-back: she comes
    first in the afternoon, and "Go on" (`next`) sees her take it and go, with nothing else to press."""
    play = start(make_client)
    assert play.state().json()["slot_done"] is False, "the guided diagnosis"
    label = play.send("serve", {"visit": CASE, "condition": "bryony_sleepless", "remedy": "sleep_tea"}).json()["state"]
    assert (label["counter"]["guides_make"], label["slot_done"]) == ("sleep_tea", False), "the guided make"
    preselected = next(r for r in label["recipes"] if r["id"] == "sleep_tea")["preselected"]
    assert preselected == CASE, "the make sheet asks who it is for, and she is chosen"
    made = play.send("make", {"recipe": "sleep_tea", "aside": preselected}).json()["state"]
    assert made["slot_done"] is False, "the label is still at the counter"
    assert [(e["set_aside"], e["calls_back"]["slot"]) for e in made["ledger"]] == [(True, "afternoon")]
    customer = play.send("next").json()["state"]
    assert customer["counter"]["beat"] in customer_visits() and customer["slot_done"] is False, "the day's ordinary customer"
    chair = play.let_customers_go().json()
    assert chair["counter"]["beat"] == "ebba_chair" and chair["slot_done"] is False, "her chair rides after the customers"
    done = play.send("next").json()["state"]
    assert (done["counter"], done["slot_done"], done["closing"] is not None) == (None, True, True), "her return hands it over"
    back = play.send("end_slot").json()["state"]
    assert (back["slot"], back["counter"]["beat"], back["counter"]["owing"]["set_aside"]) == ("afternoon", "bryony_back_for_tea", True)
    taken = play.send("next").json()
    assert [line["id"] for line in taken["said"]][0] == "bryony_takes_sleep_tea" and taken["state"]["ledger"] == []
    handed = taken["state"]
    evening = play.send("end_slot").json()["state"] if handed["counter"] is None else handed
    assert evening["slot"] == "night" and evening["counter"]["beat"] == "wilf_eels"
