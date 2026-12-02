"""Handing an owed visit its counter remedy: `HandOver(visit)`, whose rules are in `visits.py`."""

from dataclasses import replace

from ..commands import HandOver
from ..errors import Refused
from ..state import Open, State
from ..stock import take
from ..world import World
from .visits import concluded, visit_of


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
    return concluded(after, world, visit, visit.on_outcome[entry.outcome])
