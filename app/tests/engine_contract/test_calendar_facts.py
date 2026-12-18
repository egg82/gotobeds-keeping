"""What a day is: its facts from the calendar, the moon, and closed slots."""
import dataclasses
from datetime import date

import pytest

from gotobeds_app.engine import (
    EndSlot,
    Moon,
    Refused,
    Slot,
    Wait,
    World,
    apply,
    new_game,
)
from tests.engine_contract.calfix import DAY_OF, calendar, data

CAL = calendar()


def test_day_one_is_the_first_day_with_its_feast() -> None:
    f = CAL.facts(1)
    assert (f.day, f.month, f.day_of_month, f.weekday) == (1, 2, 2, "monday")
    assert f.feast is not None and (f.feast.id, f.feast.name) == ("candlemas", "Candlemas")


def test_consecutive_days_are_consecutive_dates_with_weekdays_and_no_year() -> None:
    days = [CAL.facts(d) for d in range(1, 400)]
    assert [f.weekday for f in days[:8]] == ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday", "monday"]
    assert (days[27].month, days[27].day_of_month) == (3, 1)   # 2 February + 27 days
    assert all("year" not in field.name for field in dataclasses.fields(days[0]))
    assert len({(f.month, f.day_of_month) for f in days}) == 365   # a full year of dates repeats


def test_village_names_and_events_come_from_the_events_that_hold() -> None:
    tuesday, thursday, saturday = CAL.facts(2), CAL.facts(4), CAL.facts(6)
    assert tuesday.village_names == ("Carter",) and [e.id for e in tuesday.events] == ["carter"]
    assert thursday.village_names == ("Mr Cobb",) and thursday.events[0].hour == 10
    assert saturday.village_names == () and [e.id for e in saturday.events] == ["quiet"]
    assert CAL.facts(3).events == () and CAL.facts(3).feast is None


def test_a_yearly_feast_recurs_and_a_dated_one_holds_only_on_its_dates() -> None:
    assert CAL.facts(DAY_OF["mar25"]).feast is not None
    assert CAL.facts(DAY_OF["mar25"] + 365).feast is not None
    plough = (date(2027, 1, 11) - CAL.first_day).days + 1
    assert (feast := CAL.facts(plough).feast) is not None and feast.id == "plough_monday"
    assert CAL.facts(plough + 7).feast is None


def test_the_first_listed_feast_wins_a_shared_day() -> None:
    both = calendar(feasts=[{"id": "a", "name": "A", "when": {"weekdays": ["monday"]}},
                            {"id": "b", "name": "B", "when": {"weekdays": ["monday"]}}])
    assert (feast := both.facts(1).feast) is not None and feast.id == "a"


@pytest.mark.parametrize("day,moon", [
    (1, Moon.WANING_GIBBOUS), (7, Moon.WANING_GIBBOUS), (8, Moon.LAST_QUARTER), (9, Moon.WANING_CRESCENT),
    (16, Moon.NEW), (17, Moon.WAXING_CRESCENT), (23, Moon.FIRST_QUARTER), (24, Moon.WAXING_GIBBOUS),
    (30, Moon.FULL),
])
def test_the_moon_is_the_listed_phase_on_its_date_and_between_phases_the_one_after(day: int, moon: Moon) -> None:
    assert CAL.facts(day).moon == moon   # day 1 is 2 February; day 30 is 3 March, the last listed date


def test_the_moon_is_unknown_past_the_data_and_before_it() -> None:
    assert CAL.facts(31).moon is None and CAL.facts(500).moon is None
    early = calendar(first_day="2026-01-20")
    assert early.facts(1).moon is None   # before the first listed date (1 February)
    assert calendar(moon={"source": "x", "phases": []}).facts(1).moon is None


def test_a_closure_keyed_to_an_ending_holds_only_in_that_ending() -> None:
    keyed = calendar(events=[{"id": "vigil", "name": "Vigil", "closes": ["night"], "closes_in_ending": "vigil_end",
                              "when": {"weekdays": ["monday"]}}])
    assert keyed.facts(1).closed == () and keyed.facts(1, "other").closed == ()
    assert keyed.facts(1, "vigil_end").closed == (Slot.NIGHT,)
    assert keyed.is_closed(1, Slot.NIGHT, "vigil_end") and not keyed.is_closed(1, Slot.NIGHT)


def test_a_closure_keyed_to_an_ending_waits_for_the_feast_it_plays_at() -> None:
    keyed = calendar(events=[{"id": "vigil", "name": "Vigil", "closes": ["night"], "closes_in_ending": "vigil_end",
                              "closes_after": "plough_monday", "when": {"weekdays": ["monday"]}}])
    first = keyed.next_start(0, "plough_monday")
    mondays = [d for d in range(1, 400) if keyed.facts(d).weekday == "monday"]
    closed = [d for d in mondays if keyed.is_closed(d, Slot.NIGHT, "vigil_end")]
    assert first is not None and closed == [d for d in mondays if d > first] and len(closed) < len(mondays)


def test_the_calendar_closes_a_slot_by_data() -> None:
    nights = [d for d in range(1, 120) if CAL.facts(d).closed]
    assert nights == list(range(DAY_OF["mar16"], DAY_OF["mar16"] + 9))   # 16 to 24 March: nine nights
    assert all(CAL.facts(d).closed == (Slot.NIGHT,) for d in nights)
    assert CAL.facts(DAY_OF["mar25"]).closed == ()


def play_to(day: int, slot: Slot):
    state = new_game(1, World(CAL))
    while (state.day, state.slot) != (day, slot):
        state = apply(state, EndSlot(), World(CAL))
    return state


def test_a_closed_slot_has_no_hours_and_refuses_wait() -> None:
    state = play_to(DAY_OF["mar16"], Slot.NIGHT)
    assert state.hours_left == 0
    with pytest.raises(Refused) as caught:
        apply(state, Wait(1), World(CAL))
    assert caught.value.reason == "slot_closed"
    assert apply(state, EndSlot(), World(CAL)).turn == state.turn + 1


def test_the_refusal_order_is_bad_hours_then_slot_closed_then_not_enough_hours() -> None:
    closed = play_to(DAY_OF["mar16"], Slot.NIGHT)
    for hours, reason in [(0, "bad_hours"), (-2, "bad_hours"), (1, "slot_closed"), (99, "slot_closed")]:
        with pytest.raises(Refused) as caught:
            apply(closed, Wait(hours), World(CAL))
        assert caught.value.reason == reason
    open_night = play_to(DAY_OF["mar25"], Slot.NIGHT)
    with pytest.raises(Refused) as caught:
        apply(open_night, Wait(99), World(CAL))
    assert caught.value.reason == "not_enough_hours"


def test_end_slot_passes_a_closed_slot_to_the_next_morning() -> None:
    state = apply(play_to(DAY_OF["mar16"], Slot.NIGHT), EndSlot(), World(CAL))
    assert (state.day, state.slot, state.hours_left) == (DAY_OF["mar16"] + 1, Slot.MORNING, 4)


def test_any_slot_can_be_closed_including_the_first() -> None:
    cal = calendar(events=[{"id": "shut", "name": "Shut", "closes": ["morning", "afternoon"], "when": {"weekdays": ["monday"]}}])
    state = new_game(1, World(cal))
    assert (state.slot, state.hours_left) == (Slot.MORNING, 0)
    state = apply(state, EndSlot(), World(cal))
    assert (state.slot, state.hours_left) == (Slot.AFTERNOON, 0)
    assert apply(state, EndSlot(), World(cal)).hours_left == 6
    assert data()["first_day"] == "2026-02-02"
