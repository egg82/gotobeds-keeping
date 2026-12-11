"""The first diagnosis a run serves is the guided case (docs/decisions/teaching.md, "The server refuses what the page
never offers on a guided First").
The page offers no way past her visit and the engine refuses it (`counter/guided/__init__.py`), so this holds while hers is the first
diagnosis the days bring. When content puts another diagnosis ahead of it, that case is the first served and plays with no
walk: this goes red, and what to do next is to build #817's derived walk (docs/decisions/teaching.md; `app/client/src/
diagnosis/guide/`)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Days, PlayedDay, Serve, Slot, World
from gotobeds_app.content import Library
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.players import PLAYERS
from tests.sim_contract.lib import library

SEEDS = (1, 2, 14)
"""Seed 14's random player once met another case first, by ending the slot with her at the counter."""
THROUGH = 3
PLAYERS_PLAYED = tuple(PLAYERS)
BUILD = "build #817's derived walk: a diagnosis visit now comes before the guided First's, so it is served with no walk"


def first_served(run: Run, world: World) -> str:
    visits = world.content.visit_by_id
    return next(c.visit for c in run.log if isinstance(c, Serve) and visits[c.visit].kind == "diagnosis")


def _guided(world: World) -> str:
    return next(v.id for v in world.content.visits if v.guided)


def gate(lib: Library, seed: int, player: str) -> None:
    world = lib.world()
    run = play(lib, seed, player, THROUGH, checked=False)
    assert first_served(run, world) == _guided(world), BUILD


@pytest.mark.parametrize("player", PLAYERS_PLAYED)
@pytest.mark.parametrize("seed", SEEDS)
def test_the_first_diagnosis_served_is_the_guided_case(seed: int, player: str) -> None:
    gate(library(), seed, player)


def _ahead(world: World) -> World:
    """The shipped world with an ordinary diagnosis visit placed on day 1's morning before the guided one."""
    guided = _guided(world)
    other = next(v.id for v in world.content.visits if v.kind == "diagnosis" and not v.guided and v.due_in_days is None
                 and v.when is None and v.case in library().cases)
    def put(d: PlayedDay) -> PlayedDay:
        return replace(d, beats={**d.beats, Slot.MORNING: (other, *d.beats[Slot.MORNING])}) if d.day == 1 else d

    played = tuple(put(d) for d in world.content.days.played)
    assert guided in played[0].beats[Slot.MORNING] and played[0].beats[Slot.MORNING][0] == other
    return replace(world, content=replace(world.content, days=Days(played, world.content.days.unplaced)))


def test_the_gate_goes_red_when_a_diagnosis_comes_ahead_of_the_guided_case() -> None:
    planted = replace(library(), content=_ahead(library().world()).content)
    with pytest.raises(AssertionError, match="derived walk"):
        gate(planted, 1, "diligent")
