"""The day's slots and their hours (docs/decisions/days.md, "Time is spent, never raced"): morning at the counter,
afternoon sourcing, night in the back room. A commitment states its hours before the player commits and is refused
when the slot has fewer left; looking costs nothing. The hours are tuning numbers, not yet playtested. The dates the
days fall on, and which slots are closed, come from the calendar (calendar.py)."""

from enum import Enum


class Slot(Enum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    NIGHT = "night"


ORDER = (Slot.MORNING, Slot.AFTERNOON, Slot.NIGHT)

SLOT_HOURS: dict[Slot, int] = {Slot.MORNING: 4, Slot.AFTERNOON: 4, Slot.NIGHT: 6}
"""Hours each open slot starts with."""
