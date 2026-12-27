"""WaitFor and preview_wait on a hand-built calendar: the landing day, the 400-day limit and what a wait leaves alone."""
import datetime as dt

import pytest

from gotobeds_app.engine import Calendar, Refused, Slot, State, WaitFor, World, apply, draw, new_game, preview_wait
from tests.calendar_contract.build import WEEKDAYS, cal, event, feast, iso

START = dt.date(2000, 1, 1)  # a Saturday, and day 1; 2000 is a leap year, so 2001-01-10 is day 376


def on(day: int) -> str:
    return iso(START + dt.timedelta(days=day - 1))


def world() -> Calendar:
    return cal(
        "2000-01-01",
        [feast("fair", {"each_year": [{"from": "01-10", "to": "01-12"}]}, "Fair Feast")],
        [
            event("sat", {"weekdays": ["saturday"]}),
            event("every", {"weekdays": list(WEEKDAYS)}),
            event("once", {"dates": [on(61)]}),
            event("far", {"dates": [on(400)]}),
            event("toofar", {"dates": [on(402)]}),
            event("ny", {"dates": ["1999-12-31", "2000-01-01", "2000-01-02"]}),
            event("pair", {"dates": [on(2), on(3)]}),
        ],
    )


def at(day: int, slot: Slot = Slot.MORNING, hours: int = 3, turn: int = 9, seed: int = 5) -> State:
    return State(seed=seed, day=day, slot=slot, hours_left=hours, turn=turn)


def refused(state: State, target: str) -> str:
    calendar = world()
    with pytest.raises(Refused) as via_apply:
        apply(state, WaitFor(target), World(calendar))
    with pytest.raises(Refused) as via_preview:
        preview_wait(state, World(calendar), target)
    assert via_apply.value.reason == via_preview.value.reason
    return via_apply.value.reason


LANDINGS = [("sat", 1, 8), ("sat", 8, 15), ("fair", 9, 10), ("fair", 10, 376), ("far", 1, 400), ("toofar", 3, 402)]
NO_DAY = [("once", 61), ("every", 1), ("toofar", 1), ("ny", 1), ("pair", 2)]


@pytest.mark.parametrize(("target", "start", "lands"), LANDINGS)
def test_a_wait_lands_on_the_first_later_day_the_target_begins(target: str, start: int, lands: int) -> None:
    after = apply(at(start), WaitFor(target), World(world()))
    assert after.day == lands


@pytest.mark.parametrize(("target", "start"), NO_DAY)
def test_a_target_that_does_not_begin_within_400_days_is_no_such_day(target: str, start: int) -> None:
    assert refused(at(start), target) == "no_such_day"


def test_nothing_but_day_slot_hours_and_turn_changes() -> None:
    calendar = world()
    drawn, state = draw(new_game(11, World(calendar)), "stream", ["a", "b", "c"])
    assert state.draws and drawn in "abc"
    after = apply(state, WaitFor("sat"), World(calendar))
    assert (after.seed, after.draws) == (state.seed, state.draws)
    assert after.turn == state.turn + 1


def test_next_start_gives_the_same_answer_whatever_order_the_days_are_asked_in() -> None:
    calendar = world()
    days = [300, 1, 8, 0, 375, 7, 10, 400, 2, 15, -2]
    asked = [(d, calendar.next_start(d, t)) for t in ("sat", "fair") for d in days]
    fresh = [(d, world().next_start(d, t)) for t in ("sat", "fair") for d in days]
    assert asked == fresh
    assert asked[len(days) - 1][1] is not None and asked[-1][1] is not None
