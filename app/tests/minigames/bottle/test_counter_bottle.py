"""An everyday bottle (`counter/daylight.py`): an ask pick whose reply `daylight` names a bottle case is sealed at the counter by the
`daylight` command, for the serve hour, through the real witch bottle rules. It costs no years and no night, hangs no ring,
opens no commission, and concludes the visit on its reply; `choose` refuses that pick. The case is the tests' two-layer
First (`tests/minigames/bottle/sample.py`), played as an everyday `BottleCalling`."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content.callings import BottleCalling
from gotobeds_app.engine import (
    SERVE_HOURS, Choose, Daylight, Next, Refused, State, World, apply, content_from_data, counter, from_wire, new_game, to_wire,
    years_spent,
)
from tests.back_room_contract.build import Case
from tests.minigames.bottle.sample import first
from tests.visits_contract.build import calendar, refusal, to_slot

BAND = ("water", "honey")


def bottle_content(slot: str = "afternoon") -> dict[str, Any]:
    visit = {"id": "v_wil", "villager": "wil", "kind": "ask", "source": "draft", "opening": ["l"],
             "picks": [{"outcome": "band_called", "name": "Make it up", "lines": ["l"]}],
             "on_outcome": {"band_called": {"meets": "request", "line": "l", "daylight": {"kind": "bottle", "case": "first", "miss": "m"}}}}
    beats = {"morning": [], "afternoon": [], "night": []} | {slot: ["v_wil"]}
    return {
        "villagers": [{"id": "wil", "name": "Wil", "role": "patron", "source": "draft"}],
        "ingredients": [], "remedies": [], "recipes": [], "scenes": [], "visits": [visit], "rings": [],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "text": "l", "source": "draft"},
                  {"id": "m", "speaker": "wil", "mood": "neutral", "text": "m", "source": "draft"}],
        "days": {"played": [{"day": 1, "source": "draft", **beats}], "unplaced": []},
    }


def world(slot: str = "afternoon") -> World:
    return World(calendar(), content_from_data(bottle_content(slot)), {"case": Case()}, {}, {},
                 {"first": BottleCalling(None, first(), everyday=True)})


def here(w: World, slot: str = "afternoon") -> State:
    state = to_slot(new_game(1, w), w, 1, slot)
    assert counter(state, w) == "v_wil"
    return state


def test_it_is_sealed_at_the_counter_for_the_serve_hour_and_nothing_else() -> None:
    w = world()
    before = here(w)
    after = apply(before, Daylight("v_wil", BAND), w)
    assert after.hours_left == before.hours_left - SERVE_HOURS == before.hours_left - 1
    assert years_spent(after, w) == years_spent(before, w) and after.workings == before.workings
    assert after.wall == before.wall and after.ledger == () and after.asked == before.asked
    assert after.results[-1] == ("v_wil", "band_called") and counter(after, w) is None


def test_choose_refuses_the_pick_that_makes_up_a_bottle() -> None:
    w = world()
    assert refusal(here(w), Choose("v_wil", "band_called"), w) == "daylight_pick"


def test_a_bottle_that_catches_the_wrong_thing_is_refused_for_nothing() -> None:
    w = world()
    state = here(w)
    assert refusal(state, Daylight("v_wil", ("honey", "water")), w) == "uncalled"
    assert refusal(state, Daylight("v_wil", ("water", "water")), w) == "item_used"


def test_a_miss_carries_the_askers_line_changes_nothing_and_a_later_winning_seal_concludes() -> None:
    w = world()
    state = here(w)
    with pytest.raises(Refused) as miss:
        apply(state, Daylight("v_wil", ("honey", "water")), w)
    assert (miss.value.reason, miss.value.line) == ("uncalled", "m")
    assert apply(state, Daylight("v_wil", BAND), w).results[-1] == ("v_wil", "band_called")


def test_a_refusal_that_is_not_a_miss_carries_no_line() -> None:
    w = world()
    with pytest.raises(Refused) as repeated:
        apply(here(w), Daylight("v_wil", ("water", "water")), w)
    assert (repeated.value.reason, repeated.value.line) == ("item_used", None)


def test_it_is_refused_away_from_the_counter_at_night_and_without_the_hour() -> None:
    w = world()
    state = here(w)
    assert refusal(apply(state, Next(), w), Daylight("v_wil", BAND), w) == "not_here"
    assert refusal(replace(state, hours_left=0), Daylight("v_wil", BAND), w) == "not_enough_hours"
    night = world("night")
    assert refusal(here(night, "night"), Daylight("v_wil", BAND), night) == "wrong_slot"


def test_letting_the_visitor_go_records_left_and_it_is_no_offer() -> None:
    w = world()
    after = apply(here(w), Next(), w)
    assert after.results[-1] == ("v_wil", "left")
    assert not w.content.visit_by_id["v_wil"].is_offer


def test_the_wire_form_round_trips() -> None:
    command = Daylight("v_wil", BAND)
    assert to_wire(command) == ("daylight", {"visit": "v_wil", "plan": ["water", "honey"]})
    assert from_wire(*to_wire(command)) == command


def test_a_log_from_before_the_form_was_a_field_still_reads() -> None:
    assert from_wire("bottle", {"visit": "v_wil", "layers": ["water", "honey"]}) == Daylight("v_wil", BAND)
