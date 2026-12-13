"""A played Saturday says what the water mark did (#977): the night that lands on it says the chalk in one line, the
pass's own chalk fact (`chalk_landed` in `api/views/days/passed.py`), so a Saturday reached by play is told as one passed
is. Day 13 is Saturday 14 February."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.time_views import passing
from gotobeds_app.api.views.days.passed import chalk_landed
from gotobeds_app.engine.endings.reached import Reached
from tests.api.days.test_days_passed import NAMED, START, WORKED, WORLD, at, sentence

OWED = (engine.Open("wat_kit_renewal", 20),)
"""An open commission, so the night lands on the next day and no day passes unplayed."""


def _night(day: int, state: engine.State) -> engine.State:
    return replace(state, day=day, slot=engine.Slot.NIGHT, hours_left=0, ledger=OWED)


def _said(before: engine.State) -> list[str]:
    after = engine.apply(before, engine.EndSlot(), WORLD)
    return ["".join(s.text for s in line.spans) for line in passing(before, after, engine.EndSlot(), WORLD)[1]]


def test_the_night_before_a_saturday_lands_on_its_chalk() -> None:
    saturday = range(13, 14)
    assert _said(_night(12, START)) == [sentence(at("chalk", "moved", saturday, weekday="Saturday"))]
    assert _said(_night(12, WORKED)) == [sentence(at("chalk", "still", saturday, weekday="Saturday"))]
    assert _said(_night(12, NAMED)) == [sentence(at("chalk", "named", saturday, weekday="Saturday"))]


def test_a_day_with_no_reading_says_nothing() -> None:
    assert _said(_night(11, WORKED)) == []


def test_a_pass_says_the_saturday_once() -> None:
    skipped = replace(_night(12, WORKED), ledger=())
    said = _said(skipped)
    chalk = at("chalk", "still", range(13, 14), weekday="Saturday")
    assert len(said) == 1 and said[0].count(chalk) == 1


def test_once_an_ending_is_fixed_the_chalk_is_not_said() -> None:
    saturday = replace(WORKED, day=13)
    assert chalk_landed(saturday, WORLD) is not None
    assert chalk_landed(replace(saturday, ending=Reached("nine_nights", "single", "plain")), WORLD) is None
