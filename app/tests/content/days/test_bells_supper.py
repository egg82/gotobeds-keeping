"""Lettice's supper at the Bells (docs/year.md, day 31): once her passing gossip was shown, the night of day 31 begins on
the shop's line of it, whatever the afternoon left open; without the gossip nothing comes."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.engine import EndSlot, Slot, State
from gotobeds_app.services import shipped

WORLD = shipped().world()
SCENE, SUPPER = "lettice_passes_gossip", "bells_supper"


def afternoon(shown: bool) -> State:
    """Day 31's afternoon with Nan's back-step visit still to come (Gran was kept), and the gossip shown or not."""
    return State(seed=5, day=31, slot=Slot.AFTERNOON, hours_left=4, turn=1,
                 results=(("bryony_keep_gran", "gran_kept"), *(((SCENE, "seen"),) if shown else ())))


def night(shown: bool) -> State:
    return engine.apply(afternoon(shown), EndSlot(), WORLD)


def test_the_night_of_day_31_begins_on_the_supper_once_the_gossip_was_shown() -> None:
    open_afternoon = afternoon(True)
    assert not engine.slot_done(open_afternoon, WORLD), "the afternoon is left open with work pending"
    state = night(True)
    assert (state.day, state.slot) == (31, Slot.NIGHT)
    assert engine.counter(state, WORLD) == SUPPER


def test_without_the_gossip_no_supper_comes() -> None:
    state = night(False)
    assert engine.counter(state, WORLD) != SUPPER and (state.day, state.slot) != (31, Slot.NIGHT)


def test_it_is_only_day_31s() -> None:
    assert SUPPER in WORLD.content.played_by_day[31].beats[Slot.NIGHT]
    assert not any(SUPPER in d.beats[s] for d in WORLD.content.played_by_day.values() if d.day != 31 for s in d.beats)
    assert engine.counter(replace(night(True), day=32), WORLD) != SUPPER
