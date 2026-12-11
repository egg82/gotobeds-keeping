"""WaitFor and preview_wait on a hand-built calendar: target forms, landing day, slot and hours, refusals and their order."""
import datetime as dt

import pytest

from gotobeds_app.engine import (
    Calendar,
    EndSlot,
    Refused,
    SLOT_HOURS,
    Slot,
    State,
    Wait,
    WaitFor,
    World,
    apply,
    draw,
    new_game,
    preview_wait,
)
from tests.calendar_contract.build import MORNING_HOURS, WEEKDAYS, cal, event, feast, iso

START = dt.date(2000, 1, 1)  # a Saturday, and day 1; 2000 is a leap year, so 2001-01-10 is day 376


def on(day: int) -> str:
    return iso(START + dt.timedelta(days=day - 1))


def world(**closes: list[str]) -> Calendar:
    return cal(
        "2000-01-01",
        [feast("fair", {"each_year": [{"from": "01-10", "to": "01-12"}]}, "Fair Feast")],
        [
            event("sat", {"weekdays": ["saturday"]}, closes=closes.get("sat", [])),
            event("every", {"weekdays": list(WEEKDAYS)}),
            event("once", {"dates": [on(61)]}),
            event("far", {"dates": [on(400)]}),
            event("toofar", {"dates": [on(402)]}),
            event("past", {"dates": ["1999-12-31"]}),
            event("ny", {"dates": ["1999-12-31", "2000-01-01", "2000-01-02"]}),
            event("pair", {"dates": [on(2), on(3)]}),
        ],
    )


def at(day: int, slot: Slot = Slot.MORNING, hours: int = 3, turn: int = 9, seed: int = 5) -> State:
    return State(seed=seed, day=day, slot=slot, hours_left=hours, turn=turn)


def refused(state: State, target: str, calendar: Calendar | None = None) -> str:
    calendar = calendar or world()
    with pytest.raises(Refused) as via_apply:
        apply(state, WaitFor(target), World(calendar))
    with pytest.raises(Refused) as via_preview:
        preview_wait(state, World(calendar), target)
    assert via_apply.value.reason == via_preview.value.reason
    return via_apply.value.reason


LANDINGS = [
    ("sat", 1, 8), ("sat", 3, 8), ("sat", 7, 8), ("sat", 8, 15), ("sat", 14, 15),
    ("fair", 1, 10), ("fair", 9, 10), ("fair", 10, 376), ("fair", 11, 376), ("fair", 12, 376), ("fair", 13, 376),
    ("once", 1, 61), ("once", 60, 61), ("far", 1, 400), ("toofar", 3, 402), ("pair", 1, 2),
]
NO_DAY = [("once", 61), ("once", 100), ("every", 1), ("every", 50), ("past", 1), ("toofar", 1),
          ("ny", 1), ("pair", 2), ("pair", 3)]


@pytest.mark.parametrize(("target", "start", "lands"), LANDINGS)
def test_a_wait_lands_on_the_first_later_day_the_target_begins(target: str, start: int, lands: int) -> None:
    after = apply(at(start), WaitFor(target), World(world()))
    assert after.day == lands


@pytest.mark.parametrize(("target", "start"), NO_DAY)
def test_a_target_that_does_not_begin_within_400_days_is_no_such_day(target: str, start: int) -> None:
    assert refused(at(start), target) == "no_such_day"


def test_a_run_that_began_before_day_one_does_not_begin_on_day_one() -> None:
    """`ny` holds 1999-12-31 to 2000-01-02: day 1 is inside the run, not the start of one."""
    assert refused(at(1), "ny") == "no_such_day"


def test_a_feast_id_and_an_event_id_are_both_targets() -> None:
    calendar = world()
    assert apply(at(1), WaitFor("fair"), World(calendar)).day == 10
    assert apply(at(1), WaitFor("sat"), World(calendar)).day == 8


@pytest.mark.parametrize("target", ["", "nobody", "SAT", "Sat", " sat", "sat ", "fair feast", "Fair Feast"])
def test_an_id_nobody_has_is_unknown_target(target: str) -> None:
    assert refused(at(1), target) == "unknown_target"


def test_unknown_target_is_a_different_refusal_from_no_such_day() -> None:
    assert refused(at(1), "every") == "no_such_day"
    assert refused(at(1), "every ") == "unknown_target"


def test_the_name_is_not_the_id() -> None:
    calendar = world()
    with pytest.raises(Refused) as caught:
        apply(at(1), WaitFor("Fair Feast"), World(calendar))
    assert caught.value.reason == "unknown_target"


@pytest.mark.parametrize("slot", list(Slot))
@pytest.mark.parametrize("hours", [0, 1, 3])
def test_a_wait_from_any_slot_gives_up_the_rest_of_the_day(slot: Slot, hours: int) -> None:
    after = apply(at(3, slot, hours), WaitFor("sat"), World(world()))
    assert after == State(seed=5, day=8, slot=Slot.MORNING, hours_left=MORNING_HOURS, turn=10)


def test_a_wait_from_a_slot_with_all_its_hours_unspent_still_goes() -> None:
    assert apply(at(2, Slot.NIGHT, SLOT_HOURS[Slot.NIGHT]), WaitFor("sat"), World(world())).day == 8


def test_a_wait_on_the_target_day_itself_waits_for_the_next_start() -> None:
    assert apply(at(8), WaitFor("sat"), World(world())).day == 15


def test_a_wait_from_the_night_before_lands_on_the_next_day() -> None:
    assert apply(at(7, Slot.NIGHT, 2), WaitFor("sat"), World(world())).day == 8


def test_waits_chain_a_week_at_a_time() -> None:
    calendar = world()
    state = new_game(2, World(calendar))
    for k in range(1, 6):
        state = apply(state, WaitFor("sat"), World(calendar))
        assert (state.day, state.slot, state.turn) == (1 + 7 * k, Slot.MORNING, k)


def test_a_multi_day_run_is_entered_once() -> None:
    """`fair` runs days 10-12; from inside or at the end of the run the next entry is the following year's."""
    calendar = world()
    landed = [apply(at(d), WaitFor("fair"), World(calendar)).day for d in (9, 10, 11, 12)]
    assert landed == [10, 376, 376, 376]
    year_on = apply(at(10), WaitFor("fair"), World(calendar))
    assert apply(year_on, WaitFor("fair"), World(calendar)).day == 376 + 365


def test_an_arrival_day_whose_morning_is_closed_starts_with_0_hours() -> None:
    calendar = world(sat=["morning"])
    after = apply(at(3, Slot.AFTERNOON, 2), WaitFor("sat"), World(calendar))
    assert (after.day, after.slot, after.hours_left) == (8, Slot.MORNING, 0)
    assert preview_wait(at(3), World(calendar), "sat").arrives.closed == (Slot.MORNING,)


def test_closing_other_slots_on_the_arrival_day_leaves_the_morning_open() -> None:
    after = apply(at(3), WaitFor("sat"), World(world(sat=["afternoon", "night"])))
    assert after.hours_left == MORNING_HOURS


def test_a_wait_works_from_a_closed_slot_with_no_hours() -> None:
    calendar = world(sat=["morning", "afternoon", "night"])
    state = new_game(1, World(calendar))
    assert (state.day, state.hours_left) == (1, 0)
    for _ in range(3):
        state = apply(state, WaitFor("sat"), World(calendar))
        assert (state.slot, state.hours_left) == (Slot.MORNING, 0)
    assert (state.day, state.turn) == (22, 3)
    assert apply(state, EndSlot(), World(calendar)).slot is Slot.AFTERNOON


def test_nothing_but_day_slot_hours_and_turn_changes() -> None:
    calendar = world()
    drawn, state = draw(new_game(11, World(calendar)), "stream", ["a", "b", "c"])
    assert state.draws and drawn in "abc"
    after = apply(state, WaitFor("sat"), World(calendar))
    assert (after.seed, after.draws) == (state.seed, state.draws)
    assert after.turn == state.turn + 1


def test_a_refused_wait_changes_nothing_and_play_goes_on() -> None:
    calendar = world()
    state = apply(at(1), Wait(2), World(calendar))
    for target in ("nobody", "every"):
        with pytest.raises(Refused):
            apply(state, WaitFor(target), World(calendar))
    assert state == at(1, hours=1, turn=10)
    assert apply(state, WaitFor("sat"), World(calendar)).day == 8


def test_the_preview_lists_every_passing_day_once_in_order_and_the_arrival() -> None:
    calendar = world()
    preview = preview_wait(at(3, Slot.NIGHT, 1), World(calendar), "sat")
    assert preview.target == "sat"
    assert [d.day for d in preview.days] == [3, 4, 5, 6, 7]
    assert preview.days == tuple(calendar.facts(d) for d in range(3, 8))
    assert preview.arrives == calendar.facts(8)
    assert preview.due == ()


def test_the_preview_of_a_day_ahead_has_just_today() -> None:
    preview = preview_wait(at(7), World(world()), "sat")
    assert [d.day for d in preview.days] == [7] and preview.arrives.day == 8


def test_the_preview_changes_nothing_and_is_repeatable() -> None:
    calendar, state = world(), at(3, Slot.AFTERNOON, 2)
    first = preview_wait(state, World(calendar), "fair")
    assert preview_wait(state, World(calendar), "fair") == first
    assert state == at(3, Slot.AFTERNOON, 2)
    assert (first.arrives.day, len(first.days)) == (10, 7)


def test_the_preview_names_what_the_arrival_day_holds() -> None:
    preview = preview_wait(at(1), World(world()), "fair")
    assert preview.arrives.feast is not None and preview.arrives.feast.id == "fair"
    assert preview.arrives.feast.name == "Fair Feast"


def test_next_start_is_the_landing_day_or_none() -> None:
    calendar = world()
    assert [calendar.next_start(d, "sat") for d in (1, 7, 8)] == [8, 8, 15]
    assert calendar.next_start(10, "fair") == 376
    assert calendar.next_start(1, "nobody") is None
    assert calendar.next_start(1, "every") is None
    assert calendar.next_start(1, "toofar") is None


@pytest.mark.parametrize(("target", "start", "lands"), LANDINGS)
def test_starts_by_is_next_start_without_looking_past_the_bound(target: str, start: int, lands: int):
    calendar = world()
    assert calendar.next_start(start, target) == lands
    assert calendar.starts_by(start, target, lands) and calendar.starts_by(start, target, lands + 5)
    assert not calendar.starts_by(start, target, lands - 1)


@pytest.mark.parametrize(("target", "start"), NO_DAY)
def test_starts_by_finds_no_start_where_there_is_none(target: str, start: int):
    assert not world().starts_by(start, target, start + 1000)
