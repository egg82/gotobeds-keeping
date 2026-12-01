"""No deadline falls where the player cannot act (docs/decisions.md, "A deadline falls where the player can act"): no
commission on the ledger is due on a day, and no ring on the wall holds slack through a day, that closes every slot its
work is done in. Read from the engine's own dates, so an `after` placement or a renewal is checked as it lands; the
content loader refuses the same placement before play (`content/deadline_checks.py`)."""

from gotobeds_app.content.deadline_checks import acting_slots, closed_through
from gotobeds_app.engine import Slot, State, World, holds_through

from ..violation import DEADLINE_CLOSED, Violation


def check_deadlines(state: State, world: World) -> list[Violation]:
    found: list[Violation] = []
    visits = {v.id: v for v in world.content.visits}
    for o in state.ledger:
        if o.visit in visits and closed_through(world.calendar, o.due, acting_slots(visits[o.visit])):
            found.append(Violation(DEADLINE_CLOSED, f"{o.visit} falls due on day {o.due}, where its work cannot be done"))
    for h in state.wall:
        if closed_through(world.calendar, holds_through(h), (Slot.NIGHT,)):
            found.append(Violation(DEADLINE_CLOSED, f"ring {h.ring} holds slack through day {holds_through(h)}, a closed night"))
    return found
