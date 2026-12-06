"""An ask visit's picks as the commands that take them: a `Choose`, or for a pick that makes up an everyday bottle, a
`Daylight` sealing its first winning bottle (`engine/counter/daylight.py`)."""

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Daylight, Refused, State, Visit, World, apply, counter
from gotobeds_app.minigames import bottle


def take(library: Library, visit: Visit, outcome: str) -> Choose | Daylight:
    """The command that takes `visit`'s pick `outcome`."""
    reply = visit.on_outcome.get(outcome)
    if reply is None or reply.daylight is None:
        return Choose(visit.id, outcome)
    return Daylight(visit.id, bottle.winners(library.callings[reply.daylight.case].case)[0])


def picks(state: State, library: Library, world: World) -> list[Choose | Daylight]:
    """A command per pick of the ask visit at the counter, leaving out a bottle the slot has no hour left for; empty when
    none is there."""
    visit = world.content.visit_by_id.get(counter(state, world) or "")
    if visit is None or visit.kind != "ask" or any(o.visit == visit.id for o in state.ledger):
        return []
    return [c for p in visit.picks if not isinstance(c := take(library, visit, p.outcome), Daylight) or _accepted(state, world, c)]


def _accepted(state: State, world: World, command: Daylight) -> bool:
    try:
        apply(state, command, world)
    except Refused:
        return False
    return True
