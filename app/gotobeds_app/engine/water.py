"""The water at the landing post as data (story bible, "Mardle and its people", "The water mark"): where the post read
before day one and how far the level moves in a week of each month. The sexton reads it on the days of the calendar
event `read_on` and chalks it on the church door; which readings move is the marsh's hold (`marsh/hold.py`)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Water:
    read_on: str
    """The calendar event on whose days the post is read."""
    start_inches: int
    """What the door showed on the last reading before day one."""
    weekly: tuple[int, ...]
    """Inches the level moves between readings, by the month of the later one, January first; never 0, so a mark
    that moves always shows a new number."""

    def step(self, month: int) -> int:
        return self.weekly[month - 1]
