"""Nan and Saltcote, as shipped (story bible, Story tab, "The regulars" and "Saltcote, in every game"): Nan comes in for
her linctus and her opinions; kept, she comes only to the back step with her knees quiet, and not kept she dies in April
and her daughter Agnes walks up the causeway the day after the funeral; Cobb's April count reads forty-one if she was
kept, else forty; and when she died, Bryony brings the scarf half-finished in the autumn. Each run plays the shipped
content with the steered simulator player, every invariant checked on the way."""
from dataclasses import replace
from functools import cache

from gotobeds_app.services import shipped
from gotobeds_app.engine import Slot, State, holds, saltcote_counted, when_of
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.steer import Aim, steered
from gotobeds_app.sim.run import Run

LIB = shipped()
WORLD = LIB.world()
COUNTED = LIB.content.saltcote.day if LIB.content.saltcote is not None else 0


@cache
def run(aims: tuple[Aim, ...]) -> Run:
    return play(LIB, 1, "steered", COUNTED + 1, using=steered(aims), checked=False)


def test_kept_nan_comes_to_the_back_step_agnes_stays_and_the_count_is_forty_one() -> None:
    done = run((("bryony_keep_gran", "you_asked"),))
    results = dict(done.state.results)
    assert done.failures == () and results["nan_in_for_linctus"] == "seen"
    assert results["nan_back_step_knees"] == "handed" and "nan_in_sitting" not in results
    assert "agnes_walks_home" not in results and saltcote_counted(done.state, WORLD) == 41


def test_nan_not_kept_dies_agnes_walks_home_and_the_count_is_forty() -> None:
    done = run((("bryony_keep_gran", "left"),))
    results = dict(done.state.results)
    assert done.failures == () and results["nan_in_sitting"] == "handed" and "nan_back_step_knees" not in results
    assert results["agnes_walks_home"] == "seen" and saltcote_counted(done.state, WORLD) == 40


def test_a_gran_freed_before_the_count_is_still_alive_and_still_counted() -> None:
    state = State(seed=1, day=COUNTED, slot=Slot.MORNING, hours_left=4, turn=0,
                  results=(("bryony_keep_gran", "gran_kept"), ("nan_undo_gran", "gran_freed")))
    assert saltcote_counted(state, WORLD) == 41


def test_bryony_brings_the_half_finished_scarf_only_when_nan_died() -> None:
    scarf = when_of(WORLD, "bryony_brings_scarf")
    day = next(d for d in LIB.content.days.played if "bryony_brings_scarf" in d.beats[Slot.AFTERNOON])
    on = State(seed=1, day=day.day, slot=Slot.AFTERNOON, hours_left=4, turn=0)
    assert holds(replace(on, results=(("bryony_keep_gran", "left"),)), WORLD, scarf)
    assert holds(replace(on, results=(("bryony_keep_gran", "none"),)), WORLD, scarf)
    assert not holds(replace(on, results=(("bryony_keep_gran", "gran_kept"),)), WORLD, scarf)
