"""The supply schedule (engine `schedule`, `arrivals_on`, `expected_on`, `short_between`): certain days and rumoured
days split two days after today, arrivals worked out from the calendar and placed trade visits, and who is expected
taken from the played days. The calendar is `build.calendar()`: day 1 is a Saturday, `carter` comes on Tuesdays."""
from dataclasses import fields, replace

import pytest

from gotobeds_app.engine import (
    CERTAIN_DAYS, WEEK_DAYS, Arrival, Open, Refused, RumourDay, Slot, WaitFor, World, apply, arrivals_on, expected_on, new_game,
    preview_wait, schedule, waitable,
)
from tests.content_contract.build import Data, calendar, content, data, line, put

TUESDAYS = (4, 11, 18)


def supplied() -> Data:
    """`data()` with salt from the carter, a balm recipe from mint and salt, and rumours on days 4 and 6."""
    d = data()
    d["ingredients"].append({"id": "salt", "name": "Salt", "from": [{"kind": "event", "event": "carter"}], "source": "draft"})
    d["recipes"].append({"id": "balm", "inputs": {"mint": 1, "salt": 1}, "hours": 1, "makes": "balm",
                         "known_from": {"day": 1, "slot": "morning"}, "source": "draft"})
    d["lines"] += [line("bo_heard", "bo", "Fog's lifting."), line("ann_heard", "ann", "Eels, maybe.")]
    d["rumours"] = [{"id": "fog", "day": 6, "line": "bo_heard", "source": "draft"},
                    {"id": "eels", "day": 4, "line": "ann_heard", "icon": "fish", "source": "draft"}]
    return d


def world(d: Data | None = None) -> World:
    return World(calendar(), content(supplied() if d is None else d))


@pytest.mark.parametrize("day", range(1, 15))
@pytest.mark.parametrize("slot", list(Slot))
def test_today_and_the_next_two_days_are_certain_and_the_four_after_are_rumoured(day: int, slot: Slot) -> None:
    plan = schedule(replace(new_game(1, world()), day=day, slot=slot), world())
    assert [d.day for d in plan.certain] == [day, day + 1, day + 2]
    assert [d.day for d in plan.rumoured] == [day + 3, day + 4, day + 5, day + 6]
    assert (CERTAIN_DAYS, WEEK_DAYS) == (2, 7)


def test_a_rumoured_day_has_no_arrivals_field_to_carry_a_promise() -> None:
    assert "arrivals" not in {f.name for f in fields(RumourDay)}


@pytest.mark.parametrize("today", range(1, 8))
def test_a_rumour_shows_on_its_day_only_while_that_day_lies_past_the_certain_ones(today: int) -> None:
    plan = schedule(replace(new_game(1, world()), day=today), world())
    shown = {d.day: d.rumours for d in plan.rumoured if d.rumours}
    want = {day: (rid,) for rid, day in (("eels", 4), ("fog", 6)) if today + CERTAIN_DAYS < day < today + WEEK_DAYS}
    assert shown == want


@pytest.mark.parametrize("today", range(1, 8))
def test_a_rumour_stays_on_its_day_once_the_day_turns_certain_until_the_day_is_today(today: int) -> None:
    plan = schedule(replace(new_game(1, world()), day=today), world())
    kept = {d.day: d.rumours for d in plan.certain if d.rumours}
    want = {day: (rid,) for rid, day in (("eels", 4), ("fog", 6)) if today < day <= today + CERTAIN_DAYS}
    assert kept == want


def test_the_carter_brings_what_names_him_on_his_days_and_an_event_nobody_names_brings_nothing() -> None:
    w = world()
    for day in range(1, 22):
        carter = [a for a in arrivals_on(w, day) if a.by == "event"]
        if day in TUESDAYS:
            assert carter == [Arrival("event", "carter", ("fern", "salt"))]  # content order; `market` brings nothing
        else:
            assert carter == []


def test_a_trade_visit_brings_its_offer_on_the_day_it_is_placed() -> None:
    w = world()
    assert [a for a in arrivals_on(w, 1) if a.by == "visit"] == [Arrival("visit", "bo_visit", ("mint",))]
    assert all(a.by != "visit" for d in range(2, 15) for a in arrivals_on(w, d))


def test_who_is_expected_is_each_placed_visits_villager_in_slot_order() -> None:
    w = world()
    assert expected_on(new_game(1, w), w, 1) == ("ann", "bo")
    assert all(expected_on(new_game(1, w), w, d) == () for d in range(2, 15))
    swapped = put(put(supplied(), ("days", "played", 0, "morning"), ["bo_visit"]), ("days", "played", 0, "night"), ["ann_visit"])
    put(swapped, ("days", "played", 0, "afternoon"), [])
    sw = world(swapped)
    assert expected_on(new_game(1, sw), sw, 1) == ("bo", "ann")


def test_an_arrival_names_the_owed_commissions_it_can_supply_while_they_are_open() -> None:
    w = world()
    state = replace(new_game(1, w), ledger=(Open("ann_visit", 4, owes="balm", outcome="o_tea"),))
    plan = schedule(state, w)
    assert plan.certain[0].arrivals == (Arrival("visit", "bo_visit", ("mint",), ("ann_visit",)),)
    tuesday = schedule(replace(state, day=3), w).certain[1]
    assert tuesday.arrivals == (Arrival("event", "carter", ("fern", "salt"), ("ann_visit",)),)
    lapsed = replace(state, day=3, ledger=(Open("ann_visit", 3, owes="balm", outcome="o_tea"),))
    assert schedule(lapsed, w).certain[1].arrivals[0].wanted_by == ()
    undiagnosed = replace(state, ledger=(Open("ann_visit", 4),))
    assert schedule(undiagnosed, w).certain[0].arrivals[0].wanted_by == ()


def test_once_the_last_years_are_paid_the_walk_day_shows_the_walk_and_nothing_after_it() -> None:
    w = world()
    night = replace(new_game(1, w), day=2, slot=Slot.NIGHT)
    room = schedule(replace(night, workings=((2, "keeping"),) * 7), w)  # 42 years: no walk
    assert [d.walk for d in room.certain] == [False] * 3
    assert room.certain[2].arrivals and {d.day: d.rumours for d in room.rumoured}[6] == ("fog",)
    walking = schedule(replace(night, workings=((2, "keeping"),) * 8), w)  # the walk at day 3's dawn
    assert [(d.day, d.walk) for d in walking.certain] == [(2, False), (3, True), *[(d, False) for d in range(4, 9)]]
    assert all(d.arrivals == () and d.expected == () for d in walking.certain[1:])
    assert walking.rumoured == () and len(walking.certain) == WEEK_DAYS  # the whole week is certain once the walk is set
    assert all(d.arrivals == () and d.expected == () and not d.walk for d in walking.certain[2:])


def test_a_wait_is_refused_on_or_after_the_walk_day() -> None:
    w = world()
    night = replace(new_game(1, w), day=2, slot=Slot.NIGHT)
    walking = replace(night, workings=((2, "keeping"),) * 8)  # the walk at day 3's dawn; the carter next comes on day 4
    assert preview_wait(replace(night, workings=((2, "keeping"),) * 7), w, "carter").arrives.day == 4
    with pytest.raises(Refused) as caught:
        preview_wait(walking, w, "carter")
    assert caught.value.reason == "past_the_walk"
    with pytest.raises(Refused) as applied:
        apply(walking, WaitFor("carter"), w)
    assert applied.value.reason == "past_the_walk"
    assert {x.id: x.refused for x in waitable(walking, w)}["carter"] == "past_the_walk"
