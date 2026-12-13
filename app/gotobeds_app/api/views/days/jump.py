"""The jump (docs/decisions/days.md, "Every played day is worth playing"): once an ending is fixed and the End preview
passes the winter, the days it passes are not days the shop sees, so nothing on screen places a visit, a cart or the
chalk on one."""

from .... import engine
from ....engine.passing.kept import Kept

_jumps = Kept[None, frozenset[int]]()


def jump_days(state: engine.State, world: engine.World) -> frozenset[int]:
    """The days the End preview passes from the ending day on when an ending is fixed; empty when it does not jump. Kept per
    state: the strip, its cart line and the Assessor's next visit each ask it of the same state."""
    kept = _jumps.of(state, world)
    if None not in kept:
        kept[None] = _jump_days(state, world)
    return kept[None]


def _jump_days(state: engine.State, world: engine.World) -> frozenset[int]:
    endings = world.content.endings
    if state.ending is None or endings is None or state.day > endings.day:
        return frozenset()
    skipped = [d.day for d in engine.preview_end_slot(state, world).skipped]
    return frozenset(skipped) if endings.day + 1 in skipped else frozenset()
