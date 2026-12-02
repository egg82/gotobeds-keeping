"""Handing an owed visit its counter remedy: `HandOver(visit)`, whose rules are in `visits.py`."""

from dataclasses import replace

from ..commands import HandOver
from ..errors import Refused
from ..state import Open, State
from ..stock import take
from ..world import World
from .visits import behind, concluded, counter, go, visit_of


def owed(state: State, visit: str) -> Open | None:
    """The commission for `visit` that owes a counter remedy, or None."""
    return next((o for o in state.ledger if o.visit == visit and o.owes is not None), None)


def hand_over(state: State, world: World, command: HandOver) -> State:
    entry = owed(state, command.visit)
    if entry is None or entry.owes is None or entry.outcome is None:
        raise Refused("not_owed")
    after = take(state, ((entry.owes, 1),))
    after = replace(after, results=(*after.results, (entry.visit, entry.outcome)),
                    ledger=tuple(o for o in state.ledger if o is not entry))
    visit = visit_of(world, entry.visit)
    if visit is None:
        return after
    return _came_for_it(state, concluded(after, world, visit, visit.on_outcome[entry.outcome]), world, visit.villager)


def _came_for_it(state: State, after: State, world: World, villager: str) -> State:
    """`after`, with the scene at the counter gone as by `Next()` when its `cast` holds `villager`: they came back for the
    remedy and have it now, so the scene of them waiting for it is over."""
    beat = counter(state, world)
    scene = next((s for s in world.content.scenes if s.id == beat), None)
    if beat is None or scene is None or villager not in scene.cast:
        return after
    return replace(go(after, world, beat), beat=behind(state, world))
