"""A keeper who holds the years back until a season (`players/holding.py`): before the season's first day it turns down
each offer that owes a keeping or calling back and ends the slot on a working that costs years, and from that day plays
as its player does. `waits_for_the_green` is the yes run so held, and the pace run that brings Bryony's Gran-gone-first
remark on the years."""

import random

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Command, Decline, EndSlot, Next, Renew, State, World, keepings_paid, new_game
from gotobeds_app.engine.state import replace as state_with
from gotobeds_app.sim.players.holding import first_day, holding_years
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.story.pace import pace_failures, years_scenes
from tests.content.customers.story_world import story_library
from tests.sim_contract.lib import library

LIB = library()
WORLD = LIB.world()
POLICIES = {p.name: p for p in load_policies()}
GREEN = first_day(LIB.calendar, "green")
OFFER = Choose("bryony_keep_gran", "bryony_asked")
GRAN_GONE_DAY = 164
"""The day after the story's run that waits for the green brings Bryony's Gran-gone-first remark (day 163)."""


def _always(command: Command):
    def chooser(state: State, library: Library, world: World, rng: random.Random) -> Command:
        return command
    return chooser


def _chosen(command: Command, day: int) -> Command:
    state = state_with(new_game(1, WORLD), day=day)
    return holding_years(_always(command), "green")(state, LIB, WORLD, random.Random(1))


def test_the_green_opens_on_the_calendar_and_an_unknown_season_is_refused():
    assert LIB.calendar.facts(GREEN).season == "green" != LIB.calendar.facts(GREEN - 1).season
    with pytest.raises(ValueError):
        first_day(LIB.calendar, "no_such_season")


def test_before_the_green_an_offer_owing_years_is_turned_down_and_a_renewal_ends_the_slot():
    assert WORLD.content.visit_by_id[OFFER.visit].on_outcome[OFFER.pick].works is not None, "control: the pick owes a keeping"
    assert _chosen(OFFER, GREEN - 1) == Decline(OFFER.visit)
    assert _chosen(Renew("any"), GREEN - 1) == EndSlot()
    assert _chosen(Next(), GREEN - 1) == Next()


def test_from_the_first_green_day_the_years_are_paid_as_the_player_would():
    assert _chosen(OFFER, GREEN) == OFFER
    assert _chosen(Renew("any"), GREEN) == Renew("any")


def test_the_run_that_waits_for_the_green_pays_no_years_before_it_and_brings_gran_gone_first():
    [run], _ = pace_failures(story_library(LIB), (POLICIES["waits_for_the_green"],), GRAN_GONE_DAY, seeds=1)
    assert "bryony_grey_hair_gran_gone" in years_scenes(WORLD), "control: the remark is one the years check reads"
    assert min(d for d, kind in run.state.workings if kind in ("keeping", "calling_back")) >= GREEN
    assert keepings_paid(run.state) > 0
    assert "bryony_grey_hair_gran_gone" in run.readout.first_came and "bryony_grey_hair" not in run.readout.first_came
