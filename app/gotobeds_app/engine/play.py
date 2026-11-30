"""Applying commands: the only way a state changes."""

from collections.abc import Iterable
from dataclasses import replace

from .commands import Command, EndSlot, Wait
from .day import ORDER, SLOT_HOURS, Slot
from .errors import Refused
from .state import State

__all__ = ["Refused", "apply", "new_game", "replay"]


def new_game(seed: int) -> State:
    return State(seed=seed, day=1, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0)


def _spend(state: State, hours: int) -> State:
    """A commitment of `hours`: Refused("bad_hours") below 1, Refused("not_enough_hours") over what the slot has left."""
    if hours < 1:
        raise Refused("bad_hours")
    if hours > state.hours_left:
        raise Refused("not_enough_hours")
    return replace(state, hours_left=state.hours_left - hours)


def _next_slot(state: State) -> State:
    i = ORDER.index(state.slot)
    if i + 1 < len(ORDER):
        slot, day = ORDER[i + 1], state.day
    else:
        slot, day = ORDER[0], state.day + 1
    return replace(state, slot=slot, day=day, hours_left=SLOT_HOURS[slot])


def apply(state: State, command: Command) -> State:
    """The state after `command`, its turn advanced by one; Refused leaves `state` as it was."""
    match command:
        case Wait(hours=hours):
            after = _spend(state, hours)
        case EndSlot():
            after = _next_slot(state)
    return replace(after, turn=state.turn + 1)


def replay(seed: int, commands: Iterable[Command]) -> State:
    state = new_game(seed)
    for command in commands:
        state = apply(state, command)
    return state
