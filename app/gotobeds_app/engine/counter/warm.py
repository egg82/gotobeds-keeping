"""The warm line a heavy beat is owed (docs/decisions/days.md, "A slot with nothing more in it closes on a vignette, and
the odd one is off"). Each heavy beat concluded since the last settling owes one warm line at the first idle closing
that is not an `aftermath` line: its own slot's, else the next one that day. A beat that ends its day hands it to the
first closing of the next played day, and the day after that it is dropped. Two warm lines never close in a row.

Kept in `State.draws`, so a replay and a checkpoint carry it with the other streams, and read from `State.results`:
`idle.warm.mark` is how many results had been settled, `idle.warm.first` and `idle.warm.next` the days the debt may be
paid on (the day it was first seen, then the first later day a closing came), `idle.warm.rest` that the last closing
was a warm one."""

from dataclasses import replace

from ..state import State
from ..world import World

MARK, FIRST, NEXT, REST = "idle.warm.mark", "idle.warm.first", "idle.warm.next", "idle.warm.rest"


def _put(state: State, **counts: int) -> State:
    kept = dict(state.draws)
    kept.update({f"idle.warm.{k}": n for k, n in counts.items()})
    return replace(state, draws=tuple(sorted(kept.items())))


def owed(state: State, world: World, today: bool) -> tuple[bool, State]:
    """Whether a warm line is owed at the closing now, and the state with the debt's bookkeeping: first seen, moved to
    the next day, or dropped. `today`: a heavy beat concluded in this slot or the one before it on the day; only then may
    the debt carry on to the next played day (one that ended an earlier day was handed to this day's closings alone).
    Not owed again straight after a warm line, which leaves the debt for the closing after."""
    rested = state.drawn(REST) > 0
    state = _put(state, rest=0) if rested else state
    if not _pending(state, world):
        return False, state
    first, later = state.drawn(FIRST), state.drawn(NEXT)
    if first == 0:
        state, first = _put(state, first=state.day, **({} if today else {"next": state.day})), state.day
    elif later == 0 and state.day > first:
        state, later = _put(state, next=state.day), state.day
    if state.day not in (first, later):
        return False, _put(state, mark=len(state.results), first=0, next=0)
    return not rested, state


def _pending(state: State, world: World) -> list[int]:
    """The indexes in `State.results` of the heavy beats concluded and not yet settled."""
    heavy = world.content.heavy_beats
    return [i for i in range(state.drawn(MARK), len(state.results)) if state.results[i][0] in heavy and state.results[i][1] != "none"]


def paid(state: State, world: World) -> State:
    """The state after a warm line was said: the first heavy beat owing one settled, a rest, and the debt closed when no
    other beat is still owed."""
    first, *left = _pending(state, world)
    return _put(state, mark=first + 1, rest=1, **({} if left else {"first": 0, "next": 0}))
