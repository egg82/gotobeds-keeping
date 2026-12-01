"""Entering and spending a slot: the two moves every command that touches hours or slots shares."""

from dataclasses import replace

from .calendar import Calendar
from .day import SLOT_HOURS, Slot
from .errors import Refused
from .state import State


def is_shut(state: State, calendar: Calendar, day: int, slot: Slot, ending: str | None = None) -> bool:
    """No hours can be spent in `slot` on `day`: the calendar closes it (in the `ending` being played, if any), or the
    shopkeeper sleeps through it (`State.asleep`). Every check of whether a slot is open to the player asks this, never
    the calendar alone."""
    return calendar.is_closed(day, slot, ending) or state.asleep(day, slot)


def enter(state: State, calendar: Calendar, day: int, slot: Slot) -> State:
    """`state` at the start of `slot` on `day`: its full hours, or none when the slot is shut, and no beat behind."""
    hours = 0 if is_shut(state, calendar, day, slot) else SLOT_HOURS[slot]
    return replace(state, day=day, slot=slot, hours_left=hours, beat=0)


def spend(state: State, calendar: Calendar, hours: int) -> State:
    """A commitment of `hours`, refused in this order: Refused("bad_hours") below 1, Refused("slot_closed") when the
    slot is shut, Refused("not_enough_hours") over what the slot has left."""
    if hours < 1:
        raise Refused("bad_hours")
    if is_shut(state, calendar, state.day, state.slot):
        raise Refused("slot_closed")
    if hours > state.hours_left:
        raise Refused("not_enough_hours")
    return replace(state, hours_left=state.hours_left - hours)
