"""Applying commands: the only way a state changes."""

from collections.abc import Iterable

from .counter import let_go, visits
from .counter.news import with_news_said
from .counter.ask import ask_terms, choose
from .counter.clue import find_clue
from .counter.introduce import introduce, switch, used
from .counter.aside import move_aside, set_aside
from .counter.hand_over import hand_over
from .counter.idle import close, wait
from .counter.decline import decline
from .counter.guided import refusal as guided_refusal
from .counter.lapsing.let_it_go import let_it_go
from .back_room.call import call_back
from .counter.daylight import perform
from .back_room.forgetting import burn
from .back_room.night import thread
from .back_room.release import unthread
from .back_room.renewal import renew_ring
from .back_room.stay_up import stay_up
from .commands import (Burn, CallBack, Choose, Command, Daylight, Decline, EndSlot, FindClue, HandOver, Introduce, IntroduceShop, LetItGo, Make, Name, Next, MoveAside, Renew, Serve, SetAside, Source, StayUp, Thread, Trade,
                       Terms, Unthread, Wait, WaitFor)
from .day import Slot
from .end_slot import run_end_slot, settle
from .make import make
from .passing.dawn import dawn
from .errors import Refused
from .slots import enter
from .standing.known import write
from .endings.after import refusal
from .endings.pick import fix
from .standing.you import name_player
from .state import State, replace
from .supply.source import source
from .stock import opening
from .wait import preview_wait
from .world import World

__all__ = ["Refused", "apply", "new_game", "replay"]


def new_game(seed: int, world: World) -> State:
    start = State(seed=seed, day=1, slot=Slot.MORNING, hours_left=0, turn=0, stock=opening(world.content))
    return with_news_said(fix(write(settle(enter(start, world, 1, Slot.MORNING), world), world), world), world)


def _wait_for(state: State, world: World, target: str) -> State:
    arrival = preview_wait(state, world, target).arrives.day
    return dawn(enter(let_go.let_go_day(state, world), world, arrival, Slot.MORNING), world)


def apply(state: State, command: Command, world: World) -> State:
    """The state after `command`, its turn advanced by one, any grimoire entry it makes true written
    (`standing/known.py`), the ending fixed once reached (`endings/pick.py`) and the beat at the counter still there
    unless it went (`counter/order.py`, `hold`), in that order (`counter/let_go.py`, `followed`); Refused leaves `state` as it was. Once an
    ending is fixed only its scenes and the days passing are accepted (`endings/after.py`, `refusal`)."""
    refused = refusal(state, world, command) or guided_refusal(state, world, command)
    if refused is not None:
        raise Refused(refused)
    match command:
        case Wait(hours=hours):
            after = wait(state, world, hours)
        case EndSlot():
            after = run_end_slot(close(state, world), world)[1]
        case WaitFor(target=target):
            after = _wait_for(state, world, target)
        case Next():
            after = visits.next_beat(state, world)
        case Decline():
            after = decline(state, world, command)
        case LetItGo():
            after = let_it_go(state, world, command)
        case Serve():
            after = visits.serve(state, world, command)
        case Trade():
            after = visits.trade(state, world, command)
        case HandOver():
            after = hand_over(state, world, command)
        case SetAside():
            after = set_aside(state, world, command)
        case MoveAside():
            after = move_aside(state, world, command)
        case Make():
            after = make(state, world, command)
        case Thread():
            after = thread(state, world, command)
        case Renew():
            after = renew_ring(state, world, command)
        case Name():
            after = name_player(state, command)
        case Choose():
            after = choose(state, world, command)
        case Source():
            after = source(state, world, command)
        case Unthread():
            after = unthread(state, world, command)
        case StayUp():
            after = stay_up(state, world)
        case CallBack():
            after = call_back(state, world, command)
        case Daylight():
            after = perform(state, world, command)
        case Terms():
            after = ask_terms(state, world, command)
        case Burn():
            after = burn(state, world, command)
        case FindClue():
            after = find_clue(state, world, command)
        case Introduce():
            after = introduce(state, world, command)
        case IntroduceShop():
            after = switch(state, command)
    after = replace(used(state, let_go.followed(state, after, world), command, world), turn=state.turn + 1)
    return with_news_said(after, world)


def replay(seed: int, commands: Iterable[Command], world: World, start: State | None = None) -> State:
    state = new_game(seed, world) if start is None else start
    for command in commands:
        state = apply(state, command, world)
    return state
