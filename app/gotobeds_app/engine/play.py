"""Applying commands: the only way a state changes."""

from collections.abc import Iterable
from dataclasses import replace

from .counter import visits
from .counter.ask import choose
from .back_room.night import thread
from .commands import Choose, Command, EndSlot, HandOver, Make, Name, Next, Serve, Thread, Trade, Wait, WaitFor
from .day import Slot
from .end_slot import preview_end_slot
from .make import make
from .errors import Refused
from .slots import enter, spend
from .standing.costs import walked_into_marsh
from .standing.you import name_player
from .state import State
from .stock import opening
from .wait import preview_wait
from .world import World

__all__ = ["Refused", "apply", "new_game", "replay"]


def new_game(seed: int, world: World) -> State:
    start = State(seed=seed, day=1, slot=Slot.MORNING, hours_left=0, turn=0, stock=opening(world.content))
    return enter(start, world.calendar, 1, Slot.MORNING)


def _end_slot(state: State, world: World) -> State:
    preview = preview_end_slot(state, world)
    entered = enter(visits.let_go_slot(state, world), world.calendar, preview.arrives.day, preview.next_slot)
    return visits.expire(entered, world) if preview.arrives.day > state.day else entered


def _wait_for(state: State, world: World, target: str) -> State:
    arrival = preview_wait(state, world, target).arrives.day
    return visits.expire(enter(visits.let_go_day(state, world), world.calendar, arrival, Slot.MORNING), world)


def apply(state: State, command: Command, world: World) -> State:
    """The state after `command`, its turn advanced by one; Refused leaves `state` as it was. Once the shopkeeper has
    walked into the marsh every command is refused (`walked_into_marsh`)."""
    if walked_into_marsh(state):
        raise Refused("walked_into_marsh")
    match command:
        case Wait(hours=hours):
            after = spend(state, world.calendar, hours)
        case EndSlot():
            after = _end_slot(state, world)
        case WaitFor(target=target):
            after = _wait_for(state, world, target)
        case Next():
            after = visits.next_beat(state, world)
        case Serve():
            after = visits.serve(state, world, command)
        case Trade():
            after = visits.trade(state, world, command)
        case HandOver():
            after = visits.hand_over(state, world, command)
        case Make():
            after = make(state, world, command)
        case Thread():
            after = thread(state, world, command)
        case Name():
            after = name_player(state, command)
        case Choose():
            after = choose(state, world, command)
    return replace(after, turn=state.turn + 1)


def replay(seed: int, commands: Iterable[Command], world: World) -> State:
    state = new_game(seed, world)
    for command in commands:
        state = apply(state, command, world)
    return state
