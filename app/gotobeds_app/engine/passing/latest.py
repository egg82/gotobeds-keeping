"""Where a waiting visit (`counter/waiting.py`) stands on its last waiting day: the latest it can still come, which
what looks ahead (`reach.py`) tries when the first place it comes is too soon for what it waits on."""

from ..counter.order import slot_beats
from ..counter.waiting import waits_on
from ..day import ORDER
from ..state import State
from ..world import World


def latest(state: State, world: World, beat: str) -> tuple[int, int, int] | None:
    """`beat`'s place among its last waiting day's beats, or None when it does not wait or is not there."""
    later = waits_on(state, world, beat)
    if not later:
        return None
    day, i = later[-1]
    beats = slot_beats(state, world, day, ORDER[i])
    return (day, i, beats.index(beat)) if beat in beats else None
