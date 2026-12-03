"""Letting every beat still ahead go, as a slot or a day ends (docs/systems.md, "Commands"). The first beat of the slot is
at the counter, so it goes as by `Next()`; the rest go before they reach it and are listed in `State.passed`
(`standing/met.py`)."""

from dataclasses import replace

from ..day import ORDER
from ..endings.pick import fix
from ..passing.beat_state import comes
from ..passing.kept import Kept
from ..standing.known import write
from ..state import State
from ..world import World
from . import terms
from .order import hold, slot_beats
from .visits import go, let_go_one


def _unreached(before: State, after: State, beat: str) -> State:
    """`after`, the state `before` reached as `beat` went without reaching the counter: listed in `passed`, and nobody
    of theirs arrived."""
    return replace(after, passed=(*after.passed, beat), arrived=before.arrived)


def followed(before: State, after: State, world: World) -> State:
    """`after`, the state a command reached from `before`, with its grimoire written, the ending fixed and a beat it
    made come held for next, in that order: a beat that waits on what the one before it writes comes. Every command's
    step ends here."""
    return hold(before, fix(write(after, world), world), world)


def let_go_next(state: State, world: World, at_counter: bool) -> tuple[str, State] | None:
    """The beat at the counter and the state once it has gone as a command lets it (`play.py`, `apply`): the grimoire
    written, the ending fixed and a beat it made come held for next, so a beat that waits on what the one before it
    writes comes. `at_counter` is whether the player has reached it; if not it goes unreached (`State.passed`). None when
    the counter is empty. The one step `let_go_slot` and the end-of-slot preview both take."""
    one = let_go_one(state, world)
    if one is None:
        return None
    beat, after = one
    return beat, followed(state, after if at_counter else _unreached(state, after, beat), world)


_reaching = Kept[None, frozenset[str]]()


def reaches_counter(state: State, world: World) -> frozenset[str]:
    """The beats that come to the counter as the rest of the slot goes by the step `let_go_next` takes, each beat let
    go once it comes, so nothing is served: what a beat waits on is what the ones before it leave. Kept per state."""
    kept = _reaching.of(state, world)
    if None not in kept:
        out: set[str] = set()
        gone, at_counter = state, True
        while (one := let_go_next(gone, world, at_counter)) is not None:
            out.add(one[0])
            gone, at_counter = one[1], False
        kept[None] = frozenset(out)
    return kept[None]


def let_go_slot(state: State, world: World) -> State:
    """Every beat still to come in the current slot goes as by `Next()`, one at a time. The first is at the counter; the
    rest go before they reach it (`State.passed`)."""
    at_counter = True
    while (gone := let_go_next(state, world, at_counter)) is not None:
        state, at_counter = gone[1], False
    return terms.close(state, world)


def let_go_day(state: State, world: World) -> State:
    """Every beat still to come today, this slot and the later ones, goes: the slot's as `let_go_slot` says, the later slots' before they reach the counter."""
    state = let_go_slot(state, world)
    for slot in ORDER[ORDER.index(state.slot) + 1:]:
        for beat in slot_beats(state, world, state.day, slot):
            state = _unreached(state, go(state, world, beat), beat) if comes(state, world, beat) else state
    return state
