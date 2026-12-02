"""Handing an owed visit its counter remedy: `HandOver(visit)`, whose rules are in `visits.py`."""

from ..commands import HandOver
from ..errors import Refused
from ..content import Visit
from ..state import Open, State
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
    return after if visit is None else _came_for_it(state, after, world, entry, visit)


def _came_for_it(state: State, after: State, world: World, entry: Open, visit: Visit) -> State:
    """`after`, with the scene of the villager coming back for the remedy gone as by `Next()`, since they have it now:
    the scene at the counter when its `cast` holds them, else, with the counter empty and nothing set aside for the
    commission (the call-back never came, as in a log from before it), the visit's own return scene, which takes the
    empty counter and is played by this hand-over."""
    beat = counter(state, world)
    scene = next((s for s in world.content.scenes if s.id == beat), None)
    if beat is not None and scene is not None and visit.villager in scene.cast:
        return behind(go(after, world, beat), state, world)
    if beat is None and not entry.set_aside and visit.returns is not None:
        return go(after, world, visit.returns)
    return after
