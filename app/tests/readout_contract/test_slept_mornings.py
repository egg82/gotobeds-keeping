"""The slept-mornings readout (`sim/story/slept.py`): each morning a stay-up or a releasing pays for, against those that
fall on a day with no played-day entry, counted on hand-built states with a known answer. Printed as one
`sim.slept_mornings` line per run, never a failure."""
import logging
from dataclasses import replace

import pytest

from gotobeds_app.engine import Slot, StayUp, State
from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.report import print_slept
from gotobeds_app.sim.run import Run
from gotobeds_app.sim.story.slept import Slept

WORLD = shipped().world()
PLAYED, UNPLAYED = 41, 42
assert PLAYED in WORLD.content.played_by_day and UNPLAYED not in WORLD.content.played_by_day


def _night(day: int, slept: tuple[int, ...] = ()) -> State:
    return State(seed=1, day=day, slot=Slot.NIGHT, hours_left=6, turn=0, slept=slept)


def _stay_up(readout: Readout, night: int) -> None:
    before = _night(night)
    readout.record(before, replace(before, slept=(night + 1,)), WORLD, StayUp())


def test_a_stay_up_before_a_played_day_and_one_before_an_unplayed_day_count_one_of_two() -> None:
    readout = Readout()
    _stay_up(readout, PLAYED - 1)
    _stay_up(readout, UNPLAYED - 1)
    assert readout.slept.total == 2
    assert readout.slept.unplayed == [Slept(UNPLAYED - 1, UNPLAYED)]


def test_a_command_that_sleeps_nothing_counts_nothing() -> None:
    readout = Readout()
    before = _night(UNPLAYED - 1, slept=(UNPLAYED,))
    readout.record(before, replace(before, hours_left=0), WORLD, StayUp())
    assert (readout.slept.total, readout.slept.unplayed) == (0, [])


def test_the_line_names_the_night_and_the_day_slept_and_a_run_with_none_says_so(caplog: pytest.LogCaptureFixture) -> None:
    readout = Readout()
    _stay_up(readout, UNPLAYED - 1)
    quiet = Run(2, "q", 41, _night(40), (), (), Readout(), 0)
    run = Run(1, "p", 41, _night(40), (), (), readout, 0)
    with caplog.at_level(logging.INFO, logger="gotobeds.sim"):
        print_slept(run)
        print_slept(quiet)
    fields = [getattr(r, "fields") for r in caplog.records if r.getMessage() == "sim.slept_mornings"]
    assert fields == [{"seed": 1, "player": "p", "slept": 1, "unplayed": 1, "nights": "41:42"},
                      {"seed": 2, "player": "q", "slept": 0, "unplayed": 0, "nights": "-"}]
