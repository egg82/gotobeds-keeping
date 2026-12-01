"""No deadline leaves the player no slot to act in (docs/decisions.md, "A deadline falls where the player can act"): a
commission new on the ledger has an open acting slot from the slot it was taken through its due day, and a ring newly
hung or renewed has an open night in its slack window. Read from the engine's own dates and its own shut slots
(`is_shut`: the calendar's closings and the mornings a releasing sleeps through), so an `after` placement, a renewal or
a slept morning is checked as it lands; the content loader refuses the same placement before play
(`content/deadline_checks.py`), where only the calendar's closings are known."""

from gotobeds_app.content.deadline_checks import acting_slots, can_act, ring_window
from gotobeds_app.engine import Slot, State, World, is_shut

from .violation import DEADLINE_CLOSED, Violation


def check_deadlines(state: State, after: State, world: World) -> list[Violation]:
    """What `after` newly pins that `state` did not: a ledger entry, or a ring hung or renewed (new, or its `due` changed)."""
    found: list[Violation] = []
    def shut(day: int, slot: Slot, ending: str | None) -> bool:
        return is_shut(after, world.calendar, day, slot, ending)
    visits = {v.id: v for v in world.content.visits}
    known = {o.visit for o in state.ledger}
    for o in after.ledger:
        if o.visit in visits and o.visit not in known and not can_act(
                world.calendar, (after.day, after.slot), o.due, acting_slots(visits[o.visit]), shut):
            found.append(Violation(DEADLINE_CLOSED, f"{o.visit} falls due on day {o.due} with no open slot to act in"))
    before = {h.ring: h.due for h in state.wall}
    for h in after.wall:
        if before.get(h.ring) != h.due and not can_act(world.calendar, *ring_window(h.due), (Slot.NIGHT,), shut):
            found.append(Violation(DEADLINE_CLOSED, f"ring {h.ring} has no open night from day {h.due} through its slack"))
    return found
