"""Applying commands: the only way a state changes."""

from collections.abc import Iterable
from dataclasses import replace

from .calendar import Calendar
from .commands import Command, EndSlot, Wait, WaitFor
from .day import ORDER, SLOT_HOURS, Slot
from .errors import Refused
from .state import State
from .wait import preview_wait
from .world import World

__all__ = ["Refused", "apply", "new_game", "replay"]


def _enter(state: State, calendar: Calendar, day: int, slot: Slot) -> State:
    """`state` at the start of `slot` on `day`: its full hours, or none when the slot is closed."""
    hours = 0 if calendar.is_closed(day, slot) else SLOT_HOURS[slot]
    return replace(state, day=day, slot=slot, hours_left=hours)


def new_game(seed: int, world: World) -> State:
    return _enter(State(seed=seed, day=1, slot=Slot.MORNING, hours_left=0, turn=0), world.calendar, 1, Slot.MORNING)


def _spend(state: State, calendar: Calendar, hours: int) -> State:
    """A commitment of `hours`, refused in this order: Refused("bad_hours") below 1, Refused("slot_closed") when the
    calendar closes this slot, Refused("not_enough_hours") over what the slot has left."""
    if hours < 1:
        raise Refused("bad_hours")
    if calendar.is_closed(state.day, state.slot):
        raise Refused("slot_closed")
    if hours > state.hours_left:
        raise Refused("not_enough_hours")
    return replace(state, hours_left=state.hours_left - hours)


def _next_slot(state: State, calendar: Calendar) -> State:
    i = ORDER.index(state.slot)
    if i + 1 < len(ORDER):
        return _enter(state, calendar, state.day, ORDER[i + 1])
    return _enter(state, calendar, state.day + 1, ORDER[0])


def apply(state: State, command: Command, world: World) -> State:
    """The state after `command`, its turn advanced by one; Refused leaves `state` as it was."""
    calendar = world.calendar
    match command:
        case Wait(hours=hours):
            after = _spend(state, calendar, hours)
        case EndSlot():
            after = _next_slot(state, calendar)
        case WaitFor(target=target):
            after = _enter(state, calendar, preview_wait(state, world, target).arrives.day, Slot.MORNING)
    return replace(after, turn=state.turn + 1)


def replay(seed: int, commands: Iterable[Command], world: World) -> State:
    state = new_game(seed, world)
    for command in commands:
        state = apply(state, command, world)
    return state
