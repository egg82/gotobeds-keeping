"""The jump (docs/decisions/days.md, "Every played day is worth playing"): once an ending is fixed and the End preview
passes the winter, the days it passes are not days the shop sees, so nothing on screen places a visit, a cart or the
chalk on one."""

from .... import engine


def jump_days(state: engine.State, world: engine.World) -> frozenset[int]:
    """The days the End preview passes from the ending day on when an ending is fixed; empty when it does not jump."""
    endings = world.content.endings
    if state.ending is None or endings is None or state.day > endings.day:
        return frozenset()
    skipped = [d.day for d in engine.preview_end_slot(state, world).skipped]
    return frozenset(skipped) if endings.day + 1 in skipped else frozenset()
