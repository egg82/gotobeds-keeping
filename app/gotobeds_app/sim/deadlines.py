"""No deadline leaves the player no slot to act in (docs/decisions.md, "A deadline falls where the player can act"): a
commission new on the ledger has an open acting slot from the slot it was taken through its due day, and a ring newly
hung or renewed has an open night in its slack window. Read from the engine's own dates and its own shut slots (the
calendar's closings and the mornings a releasing sleeps through), so an `after` placement, a renewal or a slept morning
is checked as it lands; the content loader refuses the same placement before play (`content/deadline_checks.py`), where
only the calendar's closings are known.

The Assessor's sealed nights are the player's doing (design ruling on #92): work they shut out is missed and counted in
the readout, never a failure, except that the shop must never take on night work the seal leaves no night for
(`SEALED_WORK_TAKEN`)."""

from gotobeds_app.content.deadline_checks import acting_slots, can_act, ring_window
from gotobeds_app.engine import Open, Slot, State, World, is_shut

from .violation import DEADLINE_CLOSED, SEALED_WORK_TAKEN, Violation


def _night_work(o: Open) -> bool:
    return o.works is not None or o.releases is not None


def check_deadlines(state: State, after: State, world: World) -> list[Violation]:
    """What `after` newly pins that `state` did not: a ledger entry or newly owed night work, or a ring hung or renewed
    (new, or its `due` changed)."""
    found: list[Violation] = []

    def unsealed(day: int, slot: Slot) -> bool:
        return world.calendar.is_closed(day, slot) or after.asleep(day, slot)

    def shut(day: int, slot: Slot) -> bool:
        return is_shut(after, world, day, slot)
    visits = {v.id: v for v in world.content.visits}
    known = {o.visit for o in state.ledger}
    owed = {o.visit for o in state.ledger if _night_work(o)}
    start = (after.day, after.slot)
    for o in after.ledger:
        if o.visit in visits and o.visit not in known and not can_act(
                world.calendar, start, o.due, acting_slots(visits[o.visit]), unsealed):
            found.append(Violation(DEADLINE_CLOSED, f"{o.visit} falls due on day {o.due} with no open slot to act in"))
        elif _night_work(o) and o.visit not in owed and not can_act(world.calendar, start, o.due, (Slot.NIGHT,), shut):
            found.append(Violation(SEALED_WORK_TAKEN, f"{o.visit} owes night work due day {o.due} with every night sealed"))
    before = {h.ring: h.due for h in state.wall}
    for h in after.wall:
        if h.due is not None and before.get(h.ring) != h.due and not can_act(world.calendar, *ring_window(h.due), (Slot.NIGHT,), unsealed):
            found.append(Violation(DEADLINE_CLOSED, f"ring {h.ring} has no open night from day {h.due} through its slack"))
    return found
