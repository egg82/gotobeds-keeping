"""An ask visit's picks as the commands that take them: a `Choose`, or for a pick that makes up an everyday bottle, a
`Bottle` sealing its first winning bottle (`engine/counter/bottle.py`)."""

from gotobeds_app.content import Library
from gotobeds_app.engine import Bottle, Choose, Refused, State, Visit, World, apply, counter
from gotobeds_app.minigames import bottle


def take(library: Library, visit: Visit, outcome: str) -> Choose | Bottle:
    """The command that takes `visit`'s pick `outcome`."""
    reply = visit.on_outcome.get(outcome)
    if reply is None or reply.bottles is None:
        return Choose(visit.id, outcome)
    return Bottle(visit.id, bottle.winners(library.callings[reply.bottles].case)[0])


def picks(state: State, library: Library, world: World) -> list[Choose | Bottle]:
    """A command per pick of the ask visit at the counter, leaving out a bottle the slot has no hour left for; empty when
    none is there."""
    visit = world.content.visit_by_id.get(counter(state, world) or "")
    if visit is None or visit.kind != "ask" or any(o.visit == visit.id for o in state.ledger):
        return []
    return [c for p in visit.picks if not isinstance(c := take(library, visit, p.outcome), Bottle) or _accepted(state, world, c)]


def _accepted(state: State, world: World, command: Bottle) -> bool:
    try:
        apply(state, command, world)
    except Refused:
        return False
    return True
