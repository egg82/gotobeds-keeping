"""The weekly habit (`players/tending.py`) in the careful policy's own run: one tending a week at most, each the first
command of the first afternoon of its week that could take it; any other command is the player's beneath."""
import random
from dataclasses import replace
from itertools import groupby

from gotobeds_app.engine import EndSlot, Slot, Source, State, new_game, sourceable
from gotobeds_app.engine.supply.bed import week_of
from gotobeds_app.sim import play
from gotobeds_app.sim.players.tending import tending_weekly
from gotobeds_app.sim.policies import load_policies, variants
from gotobeds_app.sim.policies.runs import policy_player
from gotobeds_app.sim.run import steps
from tests.sim_contract.lib import library

LIB = library()
WORLD = LIB.world()
CAREFUL = next(p for p in load_policies() if p.name == "careful")
BED = next(s.id for s in WORLD.content.sourcing if s.supply.kind == "herb_bed")


def _takes_the_bed(state: State) -> bool:
    return any(s.id == BED for s in sourceable(state, WORLD))


def test_careful_tends_the_bed_once_a_week_on_the_first_afternoon_that_takes_it() -> None:
    run = play(LIB, 1, "careful", 40, using=policy_player(WORLD, CAREFUL, variants(WORLD, CAREFUL)[0], 1), checked=False)
    befores = [before for before, _ in steps(run, WORLD)]
    tended = [i for i, command in enumerate(run.log) if isinstance(command, Source) and command.sourcing == BED]
    weeks = [week_of(WORLD, befores[i].day) for i in tended]
    assert len(weeks) >= 4 and len(set(weeks)) == len(weeks), weeks
    open_to_it = [i for i, state in enumerate(befores) if _takes_the_bed(state)]
    firsts = [next(group) for _, group in groupby(open_to_it, key=lambda i: week_of(WORLD, befores[i].day))]
    assert tended == firsts


def test_off_the_bed_s_afternoon_the_player_beneath_chooses() -> None:
    player = tending_weekly(lambda state, library, world, rng: EndSlot())
    afternoon = replace(new_game(1, WORLD), day=2, slot=Slot.AFTERNOON, hours_left=4)
    assert player(afternoon, LIB, WORLD, random.Random(1)) == Source(BED)
    picked = replace(afternoon, day=3, bought=((BED, 2),))
    assert player(picked, LIB, WORLD, random.Random(1)) == EndSlot()
    assert player(replace(picked, day=8), LIB, WORLD, random.Random(1)) == Source(BED)
    assert player(replace(afternoon, slot=Slot.MORNING), LIB, WORLD, random.Random(1)) == EndSlot()
