"""Letting every beat still ahead go, as a slot or a day ends (docs/systems/engine.md, "Commands"). The first beat of the slot is
at the counter, so it goes as by `Next()`; the rest go before they reach it and are listed in `State.passed`
(`standing/met.py`)."""

from collections.abc import Iterator

from ..day import ORDER
from ..endings.pick import fix
from ..passing.beat_state import comes
from ..passing.kept import Kept
from ..standing.known import write
from ..state import State, replace
from ..world import World
from . import terms
from .news import with_news_said
from .order import hold, slot_beats
from .lapsing.pool_echo import unrefused
from .visits import go, let_go_one


def _unreached(before: State, after: State, world: World, beat: str) -> State:
    """`after`, the state `before` reached as `beat` went without reaching the counter: listed in `passed`, nobody of
    theirs met, and an ordinary customer not turned away (`lapsing/pool_echo.py`, `unrefused`)."""
    return unrefused(before, replace(after, passed=(*after.passed, beat), met=before.met), world, beat)


def followed(before: State, after: State, world: World) -> State:
    """`after`, the state a command reached from `before`, with its grimoire written, the ending fixed and a beat it
    made come held for next, in that order: a beat that waits on what the one before it writes comes. Every command's
    step ends here."""
    return hold(before, fix(write(after, world), world), world)


def _let_go_next(state: State, world: World, at_counter: bool) -> tuple[str, State] | None:
    """The beat at the counter and the state once it has gone as a command lets it (`play.py`, `apply`): the grimoire
    written, the ending fixed and a beat it made come held for next, so a beat that waits on what the one before it
    writes comes. `at_counter` is whether the player has reached it; if not it goes unreached (`State.passed`). None when
    the counter is empty."""
    one = let_go_one(state, world, at_counter)
    if one is None:
        return None
    beat, after = one
    return beat, followed(state, after if at_counter else _unreached(state, after, world, beat), world)


def going(state: State, world: World) -> Iterator[tuple[str, State]]:
    """`_going`'s walk, kept per state: a step asks it of the same state from the end-of-slot preview, the slot's
    letting go and each wait's preview."""
    kept = _walked.of(state, world)
    if None not in kept:
        kept[None] = tuple(_going(state, world))
    return iter(kept[None])


_walked = Kept[None, tuple[tuple[str, State], ...]]()


def _going(state: State, world: World) -> Iterator[tuple[str, State]]:
    """Each beat still to come in the slot and the state once it has gone: the first at the counter, the rest unreached.
    The one walk `let_go_slot`, `reaches_counter` and the end-of-slot preview all take. Which beat comes next is the one a
    run of `Next()` brings: that run writes the once-limited line of each beat reaching the counter (`news.py`,
    `with_news_said`), and a later beat's `when` may read it (a `when` on `years`, `standing/years_line.py`), so the
    walk reads with those lines written. A beat let go unreached writes nothing, so they are left out of the state each
    step gives."""
    gone, unsaid, at_counter = state, tuple[tuple[str, str, int], ...](), True
    while (one := _let_go_next(replace(gone, said=(*gone.said, *unsaid)) if unsaid else gone, world, at_counter)) is not None:
        beat, after = one
        own = after.said[len(gone.said) + len(unsaid):]
        new = with_news_said(after, world).said[len(after.said):]
        gone, at_counter = replace(after, said=(*gone.said, *own)) if unsaid else after, False
        unsaid += new
        yield beat, gone


_reaching = Kept[None, frozenset[str]]()


def reaches_counter(state: State, world: World) -> frozenset[str]:
    """The beats that come to the counter as the rest of the slot goes by the walk `going` takes, each beat let
    go once it comes, so nothing is served: what a beat waits on is what the ones before it leave. Kept per state."""
    kept = _reaching.of(state, world)
    if None not in kept:
        kept[None] = frozenset(beat for beat, _ in going(state, world))
    return kept[None]


def let_go_slot(state: State, world: World) -> State:
    """Every beat still to come in the current slot goes as by `Next()`, one at a time. The first is at the counter; the
    rest go before they reach it (`State.passed`)."""
    for _, state in going(state, world):
        pass
    return terms.close(state, world)


_day_gone = Kept[None, State]()


def let_go_day(state: State, world: World) -> State:
    """Every beat still to come today, this slot and the later ones, goes: the slot's as `let_go_slot` says, the later
    slots' before they reach the counter. Kept per state: each feast's and event's wait preview asks it of the same one."""
    kept = _day_gone.of(state, world)
    if None not in kept:
        kept[None] = _let_go_day(state, world)
    return kept[None]


def _let_go_day(state: State, world: World) -> State:
    state = let_go_slot(state, world)
    for slot in ORDER[ORDER.index(state.slot) + 1:]:
        for beat in slot_beats(state, world, state.day, slot):
            state = _unreached(state, go(state, world, beat, False), world, beat) if comes(state, world, beat) else state
    return state
