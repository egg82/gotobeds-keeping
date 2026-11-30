"""The day's slots and their hours (docs/decisions.md, "Time is spent, never raced"): morning at the counter,
afternoon sourcing, night in the back room. A commitment states its hours before the player commits and is refused
when the slot has fewer left; looking costs nothing. The hours are tuning numbers, not yet playtested."""

from datetime import date, timedelta
from enum import Enum


class Slot(Enum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    NIGHT = "night"


ORDER = (Slot.MORNING, Slot.AFTERNOON, Slot.NIGHT)

SLOT_HOURS: dict[Slot, int] = {Slot.MORNING: 4, Slot.AFTERNOON: 4, Slot.NIGHT: 6}
"""Hours each slot starts with."""

FIRST_DAY = date(2026, 2, 2)
"""Day one: Monday 2 February, Candlemas. A placeholder until the owner confirms it; it moves into content data with
the loader. The year only lays out the weekdays (2026 puts 2 February on a Monday) and never reaches the page. No
date ends the game: the endings come from the story, so the calendar runs on."""


def date_of(day: int) -> date:
    """The calendar date of game day `day` (1 is FIRST_DAY)."""
    return FIRST_DAY + timedelta(days=day - 1)
