"""The waits a player may draw from, previewed only as far as it looks."""

from collections.abc import Iterator

from gotobeds_app.engine import Refused, State, World, preview_wait


def waits_by(state: State, world: World, horizon: int) -> Iterator[str]:
    """The ids `waitable` lists with a preview arriving by `horizon`, in its order, each previewed as it is asked for."""
    ahead = min((d.day for d in world.content.days.played if d.day > state.day), default=None)
    for target in wait_targets(world):
        if ahead is not None and not world.calendar.starts_by(state.day, target, ahead):
            continue  # it arrives after a played day, which a wait cannot pass
        try:
            arrives = preview_wait(state, world, target).arrives.day
        except Refused:
            continue
        if arrives <= horizon:
            yield target


def wait_targets(world: World) -> tuple[str, ...]:
    """The ids `waitable` lists, in its order: every feast, then every event. A draw among them, or a try of each,
    needs no preview."""
    return (*(f.id for f in world.calendar.feasts), *(e.id for e in world.calendar.events))
