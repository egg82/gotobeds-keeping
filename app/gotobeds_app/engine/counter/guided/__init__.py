"""A guided First's visit holds the day while it is at the counter (docs/decisions/teaching.md, "The server refuses what
the page never offers on a guided First"). The page offers nothing there but the case, so the engine refuses what it
never offers: `Decline` of the visit, `Next` (keeping it for later), `EndSlot`, `Wait` and `WaitFor`, each with
`GUIDED_OPEN`. The case's first diagnosis served is then the guided one however the player gets to it.
`guided_open(state, world)` is the visit's id while it is at the counter, else None."""

from ...commands import Command, Decline, EndSlot, Next, Wait, WaitFor
from ...state import State
from ...world import World
from ..order import counter
from ..visits import visit_of

GUIDED_OPEN = "guided_open"
HELD = (Next, EndSlot, Wait, WaitFor)


def guided_open(state: State, world: World) -> str | None:
    beat = counter(state, world)
    visit = None if beat is None else visit_of(world, beat)
    return visit.id if visit is not None and visit.kind == "diagnosis" and visit.guided else None


def refusal(state: State, world: World, command: Command) -> str | None:
    """`GUIDED_OPEN` for a command the guided visit at the counter holds back; None otherwise."""
    if not isinstance(command, (*HELD, Decline)):
        return None
    open_visit = guided_open(state, world)
    if open_visit is None or (isinstance(command, Decline) and command.visit != open_visit):
        return None
    return GUIDED_OPEN
