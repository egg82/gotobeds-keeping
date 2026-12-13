"""A played Saturday says what the water mark did (#977): the night that lands on it says the chalk in one line, the
pass's own chalk fact (`chalk_landed` in `api/views/days/passed.py`), with the same verbs, its `when` filled by the slot
play lands in ("This morning") where a pass says the weekday. Day 13 is Saturday 14 February."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.time_views import passing
from gotobeds_app.api.views.days.passed import chalk_landed
from gotobeds_app.engine.endings.reached import Reached
from tests.api.days.test_days_passed import NAMED, PASSED, START, WORKED, WORLD, at, frag, sentence

OWED = (engine.Open("wat_kit_renewal", 20),)
"""An open commission, so the night lands on the next day and no day passes unplayed."""


def _night(day: int, state: engine.State) -> engine.State:
    return replace(state, day=day, slot=engine.Slot.NIGHT, hours_left=0, ledger=OWED)


def _said(before: engine.State) -> list[str]:
    after = engine.apply(before, engine.EndSlot(), WORLD)
    return ["".join(s.text for s in line.spans) for line in passing(before, after, engine.EndSlot(), WORLD)[1]]


def test_the_night_before_a_saturday_lands_on_its_chalk() -> None:
    saturday, today = range(13, 14), frag(PASSED.when["morning"])
    assert _said(_night(12, START)) == [sentence(at("chalk", "moved", saturday, when=today))]
    assert _said(_night(12, WORKED)) == [sentence(at("chalk", "still", saturday, when=today))]
    assert _said(_night(12, NAMED)) == [sentence(at("chalk", "named", saturday, when=today))]


def test_the_saturday_played_is_never_said_as_on_saturday() -> None:
    for state in (START, WORKED, NAMED):
        landed = _said(_night(12, state))
        assert len(landed) == 1 and "On Saturday" not in landed[0] and landed[0].startswith("This morning ")
    afternoon = chalk_landed(replace(START, day=13, slot=engine.Slot.AFTERNOON), WORLD)
    assert afternoon is not None
    text = "".join(s.text for s in afternoon.spans)
    assert "On Saturday" not in text and text.startswith("This afternoon ")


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
