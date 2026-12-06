"""A run steered to a condition reaches it on purpose, and the test says so: a steer that stops working fails it."""

import pytest

from gotobeds_app.engine import Source, apply, new_game
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.branches.steer import asking, pinned
from gotobeds_app.sim.players import PLAYERS
from tests.content.customers.story_world import story_library
from tests.sim_contract.lib import library

LIB = story_library(library())
"""The story without the ordinary customers, whose draws would move this seed's random run."""
LEFT_ALONE = (("bryony_keep_gran", "left"),)
"""Her day-22 ask left alone, which is what brings her cottage visit on day 71."""


def _asked_on(run: Run, sourcing: str) -> set[int]:
    """The days `run` asked for `sourcing`."""
    world, state, days = LIB.world(), new_game(run.seed, LIB.world()), set[int]()
    for command in run.log:
        days |= {state.day} if command == Source(sourcing) else set()
        state = apply(state, command, world)
    return days


@pytest.mark.parametrize(("seed", "asked", "day"), [(4, 4, 7), (9, 71, 74)])
def test_a_run_steered_to_ask_bryony_for_sundew_keeps_its_calendar(seed: int, asked: int, day: int):
    """Regression: a sundew asked for on day 4 or 71 comes two days later, and her basket's day was once already shown
    certain. The run is steered to ask whenever she is at the counter, so the asking is reached on purpose."""
    run = play(LIB, seed, "random", day, using=asking(pinned(PLAYERS["random"], LEFT_ALONE), "bryony_sundew"))
    assert asked in _asked_on(run, "bryony_sundew"), "the steer never asked her for sundew that day"
    assert run.failures == ()
