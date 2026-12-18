"""The ledger of open commissions in the state: who and by when, with dates the way the calendar gives them."""
import json

from gotobeds_app import engine
from tests.api.seeded import seed
from tests.api.test_make_http import Save
from .play import CASE, SERVE, Maker, keys_anywhere, start

PROMISE: dict[str, object] = {"visit": CASE, "condition": "bryony_sleepless", "remedy": "sleep_tea"}
"""The sleep tea promised to her at the counter: her commission, owing the tea, due twelve days on."""
BRYONY = {"id": "bryony", "name": "Bryony Teale", "called": "Bryony", "portrait": "bryony"}
WAT = "wat_kit_renewal"
TOM = "bryony_tom_cough"
DUE_KEYS = {"day", "month", "day_of_month", "weekday", "years_ahead", "feast", "village_names", "moon", "events", "closed", "season", "weather"}


def test_the_ledger_is_empty_until_a_commission_is_let_go(make_client: Maker):
    play = start(make_client)
    assert play.state().json()["ledger"] == []


def test_promising_bryony_the_sleep_tea_opens_her_commission_due_twelve_days_on(make_client: Maker):
    play = start(make_client)
    ledger = play.send("serve", PROMISE).json()["state"]["ledger"]
    assert len(ledger) == 1
    entry = ledger[0]
    assert (entry["visit"], entry["villager"]) == (CASE, BRYONY)
    assert set(entry["due"]) == DUE_KEYS
    due = entry["due"]
    assert (due["day"], due["month"], due["day_of_month"], due["weekday"]) == (13, 2, 14, "saturday")
    assert (due["feast"], due["closed"]) == (None, [])
    assert due["village_names"] == ["Chalk"] and due["events"] == [{"id": "chalk", "name": "The chalk", "hour": None}]


def test_the_ledger_carries_no_year_anywhere(make_client: Maker):
    play = start(make_client)
    body = play.send("serve", PROMISE).json()
    assert body["state"]["ledger"] != []
    # A calendar year, that is: the years the workings cost (`years_spent` and the like) are a count, not a date.
    assert not any(key == "year" or key.endswith("_year") for key in keys_anywhere(body))
    assert "years_spent" in keys_anywhere(body)  # control: the scan reaches the state's nested models
    text = json.dumps(body["state"])
    assert not any(str(year) in text for year in range(1900, 2100))


def test_ending_the_slot_lets_the_beats_go_the_same_way_as_next(make_client: Maker):
    by_next, by_slot = start(make_client), start(make_client)
    by_next.send("serve", PROMISE)
    by_slot.send("serve", PROMISE)
    by_next.send("next")
    by_slot.send("end_slot")
    assert by_slot.state().json()["ledger"] == by_next.state().json()["ledger"] != []


def test_the_ledger_stays_while_days_pass_and_the_commission_is_servable_on_its_due_day(make_client: Maker):
    play = start(make_client)
    play.send("serve", PROMISE)
    save = Save.of(play.client, play.save_id)
    save.log = play.log
    seed(save, lambda s: engine.EndSlot() if s.day < 13 else None)
    play.log = save.log
    state = play.state().json()
    assert [entry["visit"] for entry in state["ledger"]] == [CASE, WAT]  # Wat was let go on day 10, due the same day
    assert state["counter"] is None
    served = play.send("serve", {"visit": WAT, "condition": "kit_asking", "remedy": "tell_kit"}).json()
    assert [entry["visit"] for entry in served["state"]["ledger"]] == [CASE]


def test_a_commission_past_its_due_day_leaves_the_ledger_and_cannot_be_served(make_client: Maker):
    play = start(make_client)
    play.send("serve", PROMISE)
    assert [entry["visit"] for entry in play.state().json()["ledger"]] == [CASE]
    save = Save.of(play.client, play.save_id)
    save.log = play.log
    seed(save, lambda s: engine.EndSlot() if s.day < 14 else None)
    play.log = save.log
    assert play.state().json()["ledger"] == []
    late = play.send("serve", SERVE)
    assert (late.status_code, late.json()) == (422, {"error": "not_here"})


def test_serving_from_the_ledger_closes_it_and_leaves_the_counter_alone(make_client: Maker):
    play = start(make_client)
    play.past_first()
    save = Save.of(play.client, play.save_id)
    save.log = play.log
    seed(save, lambda s: engine.EndSlot() if not s.ledger else None)
    play.log = save.log
    at = play.state().json()
    assert [entry["visit"] for entry in at["ledger"]] == [TOM] and at["counter"]["beat"] == "cobb_introduced"
    served = play.send("serve", {"visit": TOM, "condition": "tom_chesty", "remedy": "cough_draught"}).json()
    assert served["state"]["ledger"] == []
    assert served["state"]["counter"]["beat"] == "cobb_introduced"
    assert play.state().json()["ledger"] == []


def test_serving_at_the_counter_opens_no_commission(make_client: Maker):
    play = start(make_client)
    assert play.send("serve", SERVE).json()["state"]["ledger"] == []
    assert play.send("end_slot").json()["state"]["ledger"] == []


def test_waiting_for_a_day_lets_todays_beats_go_and_reports_the_days_passed(make_client: Maker):
    play = start(make_client)
    refused = play.send("wait_for", {"target": "carter"})
    assert (refused.status_code, refused.json()) == (422, {"error": "guided_open"})
    play.send("serve", PROMISE)
    over_day_two = play.send("wait_for", {"target": "chalk"})
    assert (over_day_two.status_code, over_day_two.json()) == (422, {"error": "played_day_between"})
    result = play.send("wait_for", {"target": "carter"}).json()
    assert [day["day"] for day in result["passed"]] == [1]
    state = result["state"]
    assert (state["day"], state["weekday"], state["counter"]["beat"]) == (2, "tuesday", "josiah_cart")
    assert [entry["visit"] for entry in state["ledger"]] == [CASE]
    assert ([s["id"] for s in result["said"]], result["meets"]) == (["days_passed"], None)
    assert result["said"][0]["spans"][0]["text"] == "A day has passed. Candlemas goes by."
