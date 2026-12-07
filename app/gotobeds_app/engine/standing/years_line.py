"""The street seeing the years spent (docs/decisions/workings.md, "The street sees the years spent"): a line keyed on a
band of the years spent (`years_band`) plays once a save, and at most one such line comes on a played day, whichever way
it comes (a news candidate, a closing). Both limits read `State.said`, which holds each line shown and the day."""

from ..counter.said import said_on
from ..state import State
from ..world import World
from .costs import years_band


def reading(state: State, world: World) -> str:
    """The band a `when` on `years` reads: the years' band, or `"none"` once a line keyed on it was shown today."""
    today = said_on(state, state.day)
    return "none" if any(x in world.content.years_lines for x in today) else years_band(state, world)
