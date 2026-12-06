"""An ask visit's picks as the commands that take them: a `Choose`, or for a pick that performs a daylight form, a
`Daylight` with the form's first winning plan: an everyday bottle's layers, a knot's charms or a smoke's herb to light, wet and tie to cut (`engine/counter/daylight.py`)."""

from collections.abc import Callable

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Daylight, Refused, State, Visit, World, apply, counter
from gotobeds_app.minigames import bottle, forget, ring


def _bottle(library: Library, case: str) -> tuple[str, ...]:
    return tuple(bottle.winners(library.callings[case].case)[0])


def _knot(library: Library, case: str) -> tuple[str, ...]:
    return ring.winners(library.threadings[case])[0].charms


def _smoke(library: Library, case: str) -> tuple[str, ...]:
    win = forget.winners(library.forgettings[case])[0]
    return (win.light or "", win.wet or "", win.cut or "")


WINNING: dict[str, Callable[[Library, str], tuple[str, ...]]] = {"bottle": _bottle, "knot": _knot, "smoke": _smoke}
"""Each daylight form kind's first winning plan for a case."""


def take(library: Library, visit: Visit, outcome: str) -> Choose | Daylight:
    """The command that takes `visit`'s pick `outcome`."""
    reply = visit.on_outcome.get(outcome)
    if reply is None or reply.daylight is None:
        return Choose(visit.id, outcome)
    return Daylight(visit.id, WINNING[reply.daylight.kind](library, reply.daylight.case))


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
