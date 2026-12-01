"""Entering and spending a slot: the two moves every command that touches hours or slots shares."""

from dataclasses import replace

from .day import SLOT_HOURS, Slot
from .errors import Refused
from .marsh.assessor import sealed_nights
from .state import State
from .world import World


def is_shut(state: State, world: World, day: int, slot: Slot, ending: str | None = None) -> bool:
    """No hours can be spent in `slot` on `day`: the calendar closes it (in the `ending` being played, if any), the
    shopkeeper sleeps through it (`State.asleep`), or it is a night the Assessor has sealed (`marsh/assessor.py`, as
    known on `state.day`). Every check of whether a slot is open to the player asks this, never the calendar alone."""
    return (world.calendar.is_closed(day, slot, ending) or state.asleep(day, slot)
            or (slot is Slot.NIGHT and day in sealed_nights(state, world)))


def enter(state: State, world: World, day: int, slot: Slot) -> State:
    """`state` at the start of `slot` on `day`: its full hours, or none when the slot is shut, and no beat behind."""
    hours = 0 if is_shut(state, world, day, slot) else SLOT_HOURS[slot]
    return replace(state, day=day, slot=slot, hours_left=hours, beat=0)


def spend(state: State, world: World, hours: int) -> State:
    """A commitment of `hours`, refused in this order: Refused("bad_hours") below 1, Refused("slot_closed") when the
    slot is shut, Refused("not_enough_hours") over what the slot has left."""
    if hours < 1:
        raise Refused("bad_hours")
    if is_shut(state, world, state.day, state.slot):
        raise Refused("slot_closed")
    if hours > state.hours_left:
        raise Refused("not_enough_hours")
    return replace(state, hours_left=state.hours_left - hours)
