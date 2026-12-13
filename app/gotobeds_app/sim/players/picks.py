"""An ask visit's picks as the commands that take them: a `Choose`, or for a pick that performs a daylight form, a
`Daylight` with the form's first winning plan for the outcome taken: an everyday bottle's layers (a side winner's for
its side outcome), a knot's charms (a knot's rooted and loose ties record different outcomes) or a smoke's herb to
light, wet and tie to cut (a smoke with a wish keeps or loses it) (`engine/counter/daylight.py`)."""

from collections.abc import Callable

from gotobeds_app.content import Library
from gotobeds_app.engine import Choose, Daylight, Refused, State, Visit, World, apply, counter
from gotobeds_app.engine.passing.kept import Kept
from gotobeds_app.minigames import bottle, forget, ring


def _bottle(library: Library, case: str, outcome: str) -> tuple[str, ...]:
    calling = library.callings[case].case
    side = calling.side is not None and outcome == calling.side.outcome
    return tuple((bottle.side_winners(calling) if side else bottle.winners(calling))[0])


def _knot(library: Library, case: str, outcome: str) -> tuple[str, ...]:
    knot = library.threadings[case]
    return next(r.charms for r in ring.winners(knot) if ring.commit(knot, ring.Plan(r.charms)).outcome == outcome)


def _smoke(library: Library, case: str, outcome: str) -> tuple[str, ...]:
    smoke = library.forgettings[case]
    win = next(p for p in forget.winners(smoke) if forget.commit(smoke, p).outcome == outcome)
    return (win.light or "", win.wet or "", win.cut or "")


WINNING: dict[str, Callable[[Library, str, str], tuple[str, ...]]] = {"bottle": _bottle, "knot": _knot, "smoke": _smoke}
"""Each daylight form kind's first winning plan for a case that records an outcome."""

_won = Kept[tuple[str, str, str], tuple[str, ...]]()
"""The plans `WINNING` gave, per library: a pure reading of the case, asked again at every step an ask visit stands."""


def _plan(library: Library, kind: str, case: str, outcome: str) -> tuple[str, ...]:
    kept = _won.of(library)
    if (kind, case, outcome) not in kept:
        kept[kind, case, outcome] = WINNING[kind](library, case, outcome)
    return kept[kind, case, outcome]


def take(library: Library, visit: Visit, outcome: str) -> Choose | Daylight:
    """The command that takes `visit`'s pick `outcome`."""
    reply = visit.on_outcome.get(outcome)
    if reply is None or reply.daylight is None:
        return Choose(visit.id, outcome)
    return Daylight(visit.id, _plan(library, reply.daylight.kind, reply.daylight.case, outcome))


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
