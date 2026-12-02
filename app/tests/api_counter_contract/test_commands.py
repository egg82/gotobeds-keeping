"""`next`, `serve` and `trade` as posted commands: what changes, what is said, and what a refusal leaves."""
from collections.abc import Mapping

import pytest

from gotobeds_app import engine

from .play import CASE, SERVE, Maker, Play, another_save, start

WILF = {"visit": "wilf_eels"}
SAID_FOR = {"sleep_tea": ("bryony_takes_sleep_tea", "real_problem"), "tonic": ("bryony_takes_tonic", "request"),
            "cordial": ("bryony_takes_cordial", "neither")}
TREATS = {"sleep_tea": "bryony_sleepless", "tonic": "gran_tired", "cordial": "gran_low"}
GOES = {"served": "bryony_goes_served", "owed": "bryony_goes_owed", "left": "bryony_goes_left"}
"""The visit's `leaves`: her exit, said last by how her visit ended while she is in the shop."""


def test_next_moves_the_counter_on_for_no_hours_and_shows_her_go(make_client: Maker):
    play = start(make_client)
    before = play.state().json()
    result = play.send("next")
    assert result.status_code == 200
    body = result.json()
    assert ([s["id"] for s in body["said"]], body["meets"], body["passed"]) == ([GOES["left"]], None, [])
    assert body["said"][0]["speaker"]["kind"] == "shop"
    assert [s["cue"] for s in body["said"][0]["spans"] if s["cue"]] == ["door"]
    assert body["state"]["commands"] == 1 and body["state"]["hours_left"] == before["hours_left"]
    assert body["state"]["counter"]["beat"] == "sleep_tea_label"


@pytest.mark.parametrize("remedy", ["cordial", "tonic"])
def test_serve_gives_what_the_visit_says_and_how_the_remedy_meets(make_client: Maker, remedy: str):
    play = start(make_client)
    result = play.send("serve", {"visit": CASE, "condition": TREATS[remedy], "remedy": remedy}).json()
    line, meets = SAID_FOR[remedy]
    assert [said["id"] for said in result["said"]] == [line, GOES["served"]]
    assert result["said"][0]["speaker"] == {"kind": "villager", "id": "bryony", "name": "Bryony Teale"}
    assert result["meets"] == meets
    assert result["state"]["hours_left"] == engine.SLOT_HOURS[engine.Slot.MORNING]
    assert result["state"]["counter"]["beat"] == "sleep_tea_label" and result["state"]["ledger"] == []


def test_the_sleep_tea_is_promised_at_the_counter_made_for_her_under_the_label_and_taken_when_she_calls_back(make_client: Maker):
    play = start(make_client)
    promised = play.send("serve", {"visit": CASE, "condition": TREATS["sleep_tea"], "remedy": "sleep_tea"}).json()
    said = [(s["id"], s["speaker"]["kind"]) for s in promised["said"]]
    assert said == [("bryony_promised_sleep_tea", "villager"), ("you_tell_bryony_tea", "shop"),
                    ("bryony_caught_out", "villager"), (GOES["owed"], "shop")] and promised["meets"] is None
    (owed,) = promised["state"]["ledger"]
    assert (owed["visit"], owed["owes"], owed["set_aside"], owed["asidable"]) == (CASE, {"id": "sleep_tea", "name": "Sleep tea"}, False, False)
    assert promised["state"]["counter"]["beat"] == "sleep_tea_label"
    refused(play, "set_aside", {"visit": CASE}, "not_in_stock")
    made = play.send("make", {"recipe": "sleep_tea", "aside": CASE}).json()
    (aside,) = made["state"]["ledger"]
    assert (made["said"], made["meets"]) == ([], None) and (aside["set_aside"], aside["asidable"]) == (True, False)
    assert (aside["calls_back"]["day"]["day"], aside["calls_back"]["slot"]) == (1, "afternoon")
    assert made["state"]["hours_left"] == engine.SLOT_HOURS[engine.Slot.MORNING] - 2
    refused(play, "set_aside", {"visit": CASE}, "already_set_aside")
    play.send("next")
    back = play.send("end_slot").json()
    assert back["state"]["counter"]["beat"] == "bryony_back_for_tea"
    handed = play.send("next").json()
    line, meets = SAID_FOR["sleep_tea"]
    assert ([said["id"] for said in handed["said"]], handed["meets"]) == ([line, GOES["served"]], meets)
    assert handed["state"]["ledger"] == [] and handed["state"]["counter"] is None
    refused(play, "set_aside", {"visit": CASE}, "not_owed")


def at_wilf(make_client: Maker) -> Play:
    """A save with Bryony let go and day one's afternoon ended: Wilf is at the counter that night."""
    play = start(make_client)
    for kind in ("next", "end_slot", "end_slot"):
        play.send(kind)
    return play


def test_trade_costs_its_hours_and_shows_no_exit_while_wilf_stays_for_the_salt_jar(make_client: Maker):
    play = at_wilf(make_client)
    result = play.send("trade", WILF).json()
    assert (result["said"], result["meets"]) == ([], None)
    assert result["state"]["hours_left"] == engine.SLOT_HOURS[engine.Slot.NIGHT] - engine.TRADE_HOURS
    assert result["state"]["counter"]["beat"] == "salt_jar_empty"


def test_the_other_commands_say_nothing_but_her_exit_when_the_slot_ends_over_her(make_client: Maker):
    play = start(make_client)
    waited = play.send("wait", {"hours": 1}).json()
    assert (waited["said"], waited["meets"]) == ([], None)
    assert waited["state"]["counter"]["beat"] == CASE
    body = play.send("end_slot", {}).json()
    assert ([s["id"] for s in body["said"]], body["meets"]) == ([GOES["left"]], None)


def refused(play: Play, kind: str, payload: Mapping[str, object], reason: str) -> None:
    """A refusal is 422 with its reason code and changes nothing a later read can see."""
    before_state, before_log = play.state().json(), play.log
    result = play.send(kind, payload)
    assert (result.status_code, result.json()) == (422, {"error": reason})
    assert play.log == before_log and play.state().json() == before_state


@pytest.mark.parametrize(("kind", "payload", "reason"), [
    ("serve", {"visit": CASE, "condition": "gran_tired", "remedy": "cordial"}, "fizzled"),
    ("serve", {"visit": CASE, "condition": "nobody", "remedy": "tonic"}, "unknown_condition"),
    ("serve", {"visit": CASE, "condition": "gran_tired", "remedy": "nothing"}, "unknown_remedy"),
    ("serve", {"visit": "wilf_eels", **{"condition": "gran_tired", "remedy": "tonic"}}, "not_here"),
    ("serve", {"visit": "nobody_at_all", "condition": "gran_tired", "remedy": "tonic"}, "not_here"),
    ("trade", {"visit": CASE}, "not_here"),
    ("trade", {"visit": "wilf_eels"}, "not_here"),
    ("serve", {"visit": CASE}, "bad_payload"),
    ("trade", {"visit": 3}, "bad_payload"),
    ("next", {"extra": 1}, "bad_payload"),
])
def test_a_refused_command_answers_422_with_its_reason_and_writes_nothing(make_client: Maker, kind: str,
                                                                          payload: Mapping[str, object], reason: str):
    refused(start(make_client), kind, payload, reason)


def test_after_the_trade_is_taken_it_is_not_here_again_and_the_counter_is_empty(make_client: Maker):
    play = at_wilf(make_client)
    play.send("trade", WILF)
    refused(play, "trade", WILF, "not_here")
    play.send("next")
    refused(play, "next", {}, "nothing_here")


def test_a_trade_with_too_few_hours_left_is_refused_and_wilf_stays_at_the_counter(make_client: Maker):
    play = at_wilf(make_client)
    left = play.send("wait", {"hours": engine.SLOT_HOURS[engine.Slot.NIGHT]}).json()["state"]
    assert (left["hours_left"], left["counter"]["beat"]) == (0, "wilf_eels")
    refused(play, "trade", WILF, "not_enough_hours")
    assert play.state().json()["counter"]["beat"] == "wilf_eels"


def test_a_served_diagnosis_cannot_be_served_again(make_client: Maker):
    play = start(make_client)
    play.send("serve", SERVE)
    refused(play, "serve", SERVE, "not_here")


def test_a_refused_serve_may_be_tried_again_with_the_same_log(make_client: Maker):
    play = start(make_client)
    refused(play, "serve", {"visit": CASE, "condition": "gran_tired", "remedy": "cordial"}, "fizzled")
    assert play.send("serve", SERVE).status_code == 200


@pytest.mark.parametrize(("kind", "payload"), [("next", {}), ("serve", SERVE), ("end_slot", {})])
def test_a_stale_after_is_409_and_writes_nothing(make_client: Maker, kind: str, payload: Mapping[str, object]):
    play = start(make_client)
    before = play.state().json()
    for after in (1, 5):
        result = play.send(kind, payload, after=after)
        assert (result.status_code, result.json()) == (409, {"error": "stale"})
    assert play.state().json() == before
    play.send("next")
    late = play.send(kind, payload, after=0)
    assert (late.status_code, late.json()) == (409, {"error": "stale"})
    assert play.state().json()["commands"] == 1


def test_a_retried_serve_that_already_landed_is_stale_not_applied_twice(make_client: Maker):
    play = start(make_client)
    assert play.send("serve", SERVE, after=0).status_code == 200
    again = play.send("serve", SERVE, after=0)
    assert (again.status_code, again.json()) == (409, {"error": "stale"})
    assert play.state().json()["commands"] == 1


def test_saves_do_not_share_a_counter(make_client: Maker):
    play = start(make_client)
    other = another_save(play)
    play.send("next")
    assert other.state().json()["counter"]["beat"] == CASE
    assert play.state().json()["counter"]["beat"] == "sleep_tea_label"
