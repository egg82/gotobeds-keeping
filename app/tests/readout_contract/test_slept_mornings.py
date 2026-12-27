"""The slept-mornings readout (`sim/story/slept.py`): each morning a stay-up or a releasing pays for, against those that
fall on a day with no played-day entry, counted on hand-built states with a known answer. Printed as one
`sim.slept_mornings` line per run, never a failure."""
from dataclasses import replace


from gotobeds_app.engine import Slot, StayUp, State
from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.story.slept import Slept

WORLD = shipped().world()
PLAYED, UNPLAYED = 44, 45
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
