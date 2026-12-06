"""The warm line a heavy beat is owed (docs/decisions/days.md, "A slot with nothing more in it closes on a vignette, and
the odd one is off"). Each heavy beat concluded since the last settling owes one warm line at the first idle closing
that is not an `aftermath` line: its own slot's, else the next one that day. A beat that ends its day hands it to the
first closing of the next played day, and the day after that it is dropped. Two warm lines never close in a row.

The debt is read from `State.results` against `State.warm` (`Warm`: how many results were settled, the days the debt may
be paid on, and whether the last closing was a warm one). This module is the only writer of `State.warm`."""

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ..state import State
    from ..world import World


@dataclass(frozen=True)
class Warm:
    """What a heavy beat is still owed in warm lines (`counter/warm.py`, the only writer). `settled`: how many of
    `State.results` were settled, so the heavy beats after it are owed a line. `first` and `later`: the days the debt may be
    paid on, the day it was first seen at a closing and the first later day one came (0: not yet). `rest`: the last closing
    was a warm line, so the next is not."""
    settled: int = 0
    first: int = 0
    later: int = 0
    rest: bool = False


def _pending(state: "State", world: "World") -> list[int]:
    """The indexes in `State.results` of the heavy beats concluded and not yet settled."""
    heavy = world.content.heavy_beats
    return [i for i in range(state.warm.settled, len(state.results)) if state.results[i][0] in heavy and state.results[i][1] != "none"]


def owed(state: "State", world: "World", today: bool) -> tuple[bool, "State"]:
    """Whether a warm line is owed at the closing now, and the state with the debt's bookkeeping: first seen, moved to
    the next day, or dropped. `today`: a heavy beat concluded in this slot or the one before it on the day; only then may
    the debt carry on to the next played day (one that ended an earlier day was handed to this day's closings alone).
    Not owed again straight after a warm line, which leaves the debt for the closing after."""
    warm, rested = state.warm, state.warm.rest
    if rested:
        state = replace(state, warm=replace(warm, rest=False))
    if not _pending(state, world):
        return False, state
    warm = state.warm
    if warm.first == 0:
        warm = replace(warm, first=state.day, later=0 if today else state.day)
    elif warm.later == 0 and state.day > warm.first:
        warm = replace(warm, later=state.day)
    if state.day not in (warm.first, warm.later):
        return False, replace(state, warm=Warm(settled=len(state.results), rest=warm.rest))
    return not rested, replace(state, warm=warm)


def paid(state: "State", world: "World") -> "State":
    """The state after a warm line was said: the first heavy beat owing one settled, a rest, and the debt closed when no
    other beat is still owed."""
    first, *left = _pending(state, world)
    warm = replace(state.warm, settled=first + 1, rest=True)
    return replace(state, warm=warm if left else replace(warm, first=0, later=0))
