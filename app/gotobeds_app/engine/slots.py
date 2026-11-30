"""Entering and spending a slot: the two moves every command that touches hours or slots shares."""

from dataclasses import replace

from .calendar import Calendar
from .day import SLOT_HOURS, Slot
from .errors import Refused
from .state import State


def enter(state: State, calendar: Calendar, day: int, slot: Slot) -> State:
    """`state` at the start of `slot` on `day`: its full hours, or none when the slot is closed, and no beat behind."""
    hours = 0 if calendar.is_closed(day, slot) else SLOT_HOURS[slot]
    return replace(state, day=day, slot=slot, hours_left=hours, beat=0)


def spend(state: State, calendar: Calendar, hours: int) -> State:
    """A commitment of `hours`, refused in this order: Refused("bad_hours") below 1, Refused("slot_closed") when the
    calendar closes this slot, Refused("not_enough_hours") over what the slot has left."""
    if hours < 1:
        raise Refused("bad_hours")
    if calendar.is_closed(state.day, state.slot):
        raise Refused("slot_closed")
    if hours > state.hours_left:
        raise Refused("not_enough_hours")
    return replace(state, hours_left=state.hours_left - hours)
