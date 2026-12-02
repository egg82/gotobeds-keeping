"""Letting every beat still ahead go, as a slot or a day ends (docs/systems.md, "Commands"). The first beat of the slot is
at the counter, so it goes as by `Next()`; the rest go before they reach it and are listed in `State.passed`
(`standing/met.py`)."""

from dataclasses import replace

from ..day import ORDER
from ..passing.beat_state import comes
from ..state import State
from ..world import World
from . import terms
from .order import slot_beats
from .visits import go, let_go_one


def _unreached(state: State, beat: str) -> State:
    return replace(state, passed=(*state.passed, beat))


def let_go_slot(state: State, world: World) -> State:
    """Every beat still to come in the current slot goes as by `Next()`, one at a time. The first is at the counter; the
    rest go before they reach it (`State.passed`)."""
    at_counter = True
    while (gone := let_go_one(state, world)) is not None:
        state = gone[1] if at_counter else _unreached(gone[1], gone[0])
        at_counter = False
    return terms.close(state, world)


def let_go_day(state: State, world: World) -> State:
    """Every beat still to come today, this slot and the later ones, goes: the slot's as `let_go_slot` says, the later slots' before they reach the counter."""
    state = let_go_slot(state, world)
    for slot in ORDER[ORDER.index(state.slot) + 1:]:
        for beat in slot_beats(state, world, state.day, slot):
            state = _unreached(go(state, world, beat), beat) if comes(state, world, beat) else state
    return state
