"""An empty slot is never offered (docs/decisions/days.md, "Every played day is worth playing"): wherever ending a slot
or a wait lands, there is something in it, read from what the engine offers the page, unless content has run out or a
morning has work open before an ending is fixed (a wait stays the player's choice). A sourcing counts while work is open, on a played day or
when it comes with a calendar event; the herb bed on a day the story does not fill counts only while what it brings
would let something owed be made. A wait for an event that brings a sourcing (the carter) lands where one is offered:
ending the slots from an arrival morning with nothing to play reaches that day's afternoon with the sourcing accepted."""

from gotobeds_app.engine import (EndSlot, Refused, Slot, State, World, apply, call_work, counter, feeds_owed, forget_work, makeable,
                                 night_work, release_work, renewals, slot_done, sourceable)

from .violation import EMPTY_SLOT, WAIT_UNUSABLE, Violation


def _offers_something(state: State, world: World) -> bool:
    return (counter(state, world) is not None or bool(makeable(state, world))
            or any(not o.promised or (o.owes is not None and not o.set_aside and state.held(o.owes) > 0) for o in state.ledger)
            or any(w.refused is None for w in (*night_work(state, world), *renewals(state, world), *release_work(state, world),
                                               *call_work(state, world), *forget_work(state, world)))
            or (bool(state.ledger) and any(s.supply.kind == "event" or _played(state, world)
                                           or (s.supply.kind == "herb_bed" and feeds_owed(state, world, s))
                                           for s in sourceable(state, world))))


def _played(state: State, world: World) -> bool:
    return any(d.day == state.day for d in world.content.days.played)


def check_landing(state: State, world: World) -> list[Violation]:
    played = world.content.days.played
    if not played or state.day > played[-1].day or (state.slot is Slot.MORNING and state.ledger and state.ending is None):
        return []
    if _offers_something(state, world):
        return []
    return [Violation(EMPTY_SLOT, f"day {state.day} {state.slot.value} is offered with nothing in it")]


def check_wait_usable(after: State, target: str, world: World) -> list[Violation]:
    """`after` is a committed `WaitFor(target)`: when `target` brings a sourcing and the arrival morning has nothing to
    play, the first afternoon that ending slots reaches accepts it. A morning with a beat is the player's: day 2's carter
    scene takes the bottle the cart would."""
    brings = {s.id for s in world.content.sourcing if s.supply.kind == "event" and s.supply.ref == target}
    if not brings or not slot_done(after, world):
        return []
    state = after
    while state.day == after.day:
        if state.slot is Slot.AFTERNOON and brings & {s.id for s in sourceable(state, world)}:
            return []
        try:
            state = apply(state, EndSlot(), world)
        except Refused:
            break
    return [Violation(WAIT_UNUSABLE, f"a wait for {target} reached day {after.day} with no {target} sourcing accepted in its afternoon")]
