"""The marsh's hold as the play routes show it: the water mark chalked on the church door."""

from typing import Literal

from pydantic import BaseModel

from ... import engine


class ChalkReadingView(BaseModel):
    inches: int
    """The level the sexton chalked, in inches, for the rules: the page shows `stuck`, not the number."""
    stuck: bool
    """It did not move from the reading before."""


class ChalkView(BaseModel):
    """The church door, seen through the shop window."""

    readings: list[ChalkReadingView]
    """The last readings chalked one under another, oldest first; the last is the mark as it stands."""
    weeks_stuck: int
    """Readings in a row, up to the latest, that did not move."""
    seen: bool
    """The shop has seen its first real reading, the first Saturday after day one: until then the page says nothing of how
    the mark moved last time."""
    crowd: list[Literal["waiting", "passing"]]
    """Who is at the church door, one entry each: waiting for the chalk while the mark moves, passing it by on the first
    still Saturday, and nobody from the second."""


def chalk_view(state: engine.State, world: engine.World) -> ChalkView | None:
    mark = engine.chalk(state, world)
    if mark is None:
        return None
    return ChalkView(readings=[ChalkReadingView(inches=r.inches, stuck=r.stuck) for r in mark.shown],
                     weeks_stuck=mark.weeks_stuck, seen=mark.seen, crowd=list(mark.crowd))
