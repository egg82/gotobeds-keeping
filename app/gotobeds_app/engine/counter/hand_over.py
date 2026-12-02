"""Handing an owed visit its counter remedy: `HandOver(visit)`, whose rules are in `visits.py`."""

from ..commands import HandOver
from ..errors import Refused
from ..state import State
from ..stock import take
from ..world import World
from .order import behind, counter
from .visits import give, go, owed, visit_of


def hand_over(state: State, world: World, command: HandOver) -> State:
    entry = owed(state, command.visit)
    if entry is None or entry.owes is None or entry.outcome is None:
        raise Refused("not_owed")
    after = give(state if entry.set_aside else take(state, ((entry.owes, 1),)), world, entry)
    visit = visit_of(world, entry.visit)
    return after if visit is None else _came_for_it(state, after, world, visit.villager)


def _came_for_it(state: State, after: State, world: World, villager: str) -> State:
    """`after`, with the scene at the counter gone as by `Next()` when its `cast` holds `villager`: they came back for the
    remedy and have it now, so the scene of them waiting for it is over."""
    beat = counter(state, world)
    scene = next((s for s in world.content.scenes if s.id == beat), None)
    if beat is None or scene is None or villager not in scene.cast:
        return after
    return behind(go(after, world, beat), state, world)
