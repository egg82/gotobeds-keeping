"""Calling back (`back_room/call.py`), end to end through the real witch bottle rules: a visit owed a calling back is
sealed at night for the keeping price in years, recorded so it sticks the water mark, uses up its sundew, and hangs its
ring with no due date (design ruling on #99). The cases are the tests' two-layer First and Lettice's bottle
(`tests/minigames/bottle/sample.py`), played as the content package's `BottleCalling`."""
from dataclasses import replace
from typing import Any

from gotobeds_app.content.callings import BottleCalling
from gotobeds_app.engine import (
    NIGHT_WORK_HOURS, CallBack, Hung, Refused, Serve, State, World, apply, call_work, content_from_data, from_wire,
    keeping_price, keepings_paid, new_game, to_wire, years_spent,
)
from gotobeds_app.engine.back_room.wall import is_due, give_way
from tests.back_room_contract.build import Case
from tests.minigames.bottle.sample import first, lettice
from tests.visits_contract.build import calendar, refusal, to_slot

BAND = ("water", "honey")
JORY = ("sundew", "water", "braid", "mirror", "honey")


def call_content() -> dict[str, Any]:
    on = {"o_renew": {"meets": "request", "line": "l", "calls": "first"},
          "o_real": {"meets": "real_problem", "line": "l", "calls": "lettice"},
          "o_odd": {"meets": "neither", "line": "l"}, "o_tea": {"meets": "neither", "line": "l"}}
    visit = {"id": "v_pat", "villager": "pat", "kind": "diagnosis", "source": "draft", "case": "case", "due_in_days": 2,
             "request": ["l"], "on_outcome": on}
    return {
        "villagers": [{"id": "pat", "name": "Pat", "role": "patron", "source": "draft"}],
        "ingredients": [{"id": "sundew", "name": "Sundew", "from": [{"kind": "forage", "villager": "pat"}], "source": "draft"}],
        "remedies": [], "recipes": [], "scenes": [], "visits": [visit],
        "lines": [{"id": "l", "speaker": "shop", "mood": "neutral", "text": "l", "source": "draft"}],
        "days": {"played": [{"day": 1, "morning": ["v_pat"], "afternoon": [], "night": [], "source": "draft"}], "unplaced": []},
        "rings": [{"id": "band", "name": "Band", "subject": "Band", "strip": "Band", "villager": "pat", "kept": None, "calling_back": True, "holders": ["pat"], "source": "draft"},
                  {"id": "jory", "name": "Jory", "subject": "Jory", "strip": "Jory", "villager": "pat", "kept": None, "calling_back": True, "holders": ["pat"], "source": "draft"}],
    }


def world() -> World:
    return World(calendar(), content_from_data(call_content()), {"case": Case()}, {}, {},
                 {"first": BottleCalling("band", first()), "lettice": BottleCalling("jory", lettice())})


def owed(w: World, remedy: str = "renew") -> State:
    return to_slot(apply(new_game(1, w), Serve("v_pat", "c1", remedy), w), w, 1, "night")


def test_a_serve_whose_reply_calls_leaves_the_visit_owed_that_calling() -> None:
    w = world()
    [entry] = apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w).ledger
    assert (entry.visit, entry.calls, entry.works, entry.releases, entry.owes) == ("v_pat", "first", None, None, None)
    assert entry.at_night and entry.promised


def test_the_listing_is_the_seal_preview_and_names_the_keeping_price() -> None:
    w = world()
    night = owed(w)
    [work] = call_work(night, w)
    assert (work.visit, work.calling, work.ring, work.due, work.hours, work.refused) == (
        "v_pat", "first", "band", 3, NIGHT_WORK_HOURS, None)
    assert work.years == keeping_price(night) == 3
    [before] = call_work(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w)
    assert before.refused == "not_night"


def test_the_price_shown_is_the_price_paid() -> None:
    w = world()
    night = replace(owed(w), workings=((0, "keeping"), (0, "calling_back")))
    [work] = call_work(night, w)
    after = apply(night, CallBack("v_pat", BAND), w)
    assert years_spent(after, w) - years_spent(night, w) == work.years == 5


def test_a_calling_back_takes_the_night_pays_years_and_sticks_like_a_keeping() -> None:
    w = world()
    night = owed(w)
    after = apply(night, CallBack("v_pat", BAND), w)
    assert after.hours_left == night.hours_left - NIGHT_WORK_HOURS
    assert after.workings == ((1, "calling_back"),)
    assert keepings_paid(after) == 1 and years_spent(after, w) == 3
    assert after.ledger == () and after.results[-1] == ("v_pat", "band_called")


def test_it_hangs_its_ring_held_by_the_water_with_the_case_and_night_on_it() -> None:
    w = world()
    after = apply(owed(w), CallBack("v_pat", BAND), w)
    assert after.wall == (Hung("band", None, ("pat",), called=("first", 1)),)
    assert not is_due(replace(after, day=400), after.wall[0])
    assert give_way(replace(after, day=400), w).wall == after.wall


def test_a_bottle_that_calls_the_wrong_thing_is_refused_and_costs_nothing() -> None:
    w = world()
    night = owed(w)
    assert refusal(night, CallBack("v_pat", ("honey", "water")), w) == "uncalled"
    assert refusal(night, CallBack("v_pat", ("water", "water")), w) == "item_used"


def test_refusals_before_the_bottle_is_read() -> None:
    w = world()
    assert refusal(owed(w), CallBack("v_nobody", BAND), w) == "no_calling"
    day = apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w)
    assert refusal(day, CallBack("v_pat", BAND), w) == "not_night"


def test_sundew_is_used_up_and_without_it_the_seal_is_refused_free() -> None:
    w = world()
    night = owed(w, "real")
    assert refusal(night, CallBack("v_pat", JORY), w) == "not_in_stock"
    stocked = replace(night, stock=(("sundew", 1),))
    after = apply(stocked, CallBack("v_pat", JORY), w)
    assert after.held("sundew") == 0 and after.results[-1] == ("v_pat", "jory_comes")
    assert after.wall[0].ring == "jory"


def test_the_command_round_trips_its_wire_form() -> None:
    command = CallBack("v_pat", BAND)
    assert to_wire(command) == ("call_back", {"visit": "v_pat", "layers": ["water", "honey"]})
    assert from_wire(*to_wire(command)) == command
    try:
        from_wire("call_back", {"visit": "v_pat"})
    except Refused as refused:
        assert refused.reason == "bad_payload"
    else:
        raise AssertionError("not refused")
