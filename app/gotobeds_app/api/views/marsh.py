"""The marsh's hold as the play routes show it: the water mark chalked on the church door."""

from pydantic import BaseModel

from ... import engine


class ChalkReadingView(BaseModel):
    inches: int
    """The level the sexton chalked: the page writes it in feet and inches."""
    stuck: bool
    """It did not move from the reading before."""


class ChalkView(BaseModel):
    """The church door, seen through the shop window."""

    readings: list[ChalkReadingView]
    """The last readings chalked one under another, oldest first; the last is the mark as it stands."""
    weeks_stuck: int
    """Readings in a row, up to the latest, that did not move."""


def chalk_view(state: engine.State, world: engine.World) -> ChalkView | None:
    mark = engine.chalk(state, world.calendar)
    if mark is None:
        return None
    return ChalkView(readings=[ChalkReadingView(inches=r.inches, stuck=r.stuck) for r in mark.shown],
                     weeks_stuck=mark.weeks_stuck)
