"""The moon as data: principal phase dates in, a phase name per day out. Past the data the moon is unknown (None), never
guessed."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import date
from enum import Enum


class Moon(Enum):
    NEW = "new"
    WAXING_CRESCENT = "waxing_crescent"
    FIRST_QUARTER = "first_quarter"
    WAXING_GIBBOUS = "waxing_gibbous"
    FULL = "full"
    WANING_GIBBOUS = "waning_gibbous"
    LAST_QUARTER = "last_quarter"
    WANING_CRESCENT = "waning_crescent"


PRINCIPAL = (Moon.NEW, Moon.FIRST_QUARTER, Moon.FULL, Moon.LAST_QUARTER)
"""The principal phases, in the order they follow one another."""

_BETWEEN = {Moon.NEW: Moon.WAXING_CRESCENT, Moon.FIRST_QUARTER: Moon.WAXING_GIBBOUS, Moon.FULL: Moon.WANING_GIBBOUS,
            Moon.LAST_QUARTER: Moon.WANING_CRESCENT}


@dataclass(frozen=True)
class MoonTable:
    """Principal phases, ascending by date, each the one after the previous in `PRINCIPAL` order (checked by the
    parser). May be empty: the moon is then unknown on every day."""

    phases: tuple[tuple[date, Moon], ...] = ()

    def on(self, day: date) -> Moon | None:
        """The phase on `day`: the principal phase on its date, otherwise the phase between that one and the next
        (waxing_crescent after new, waxing_gibbous after first_quarter, waning_gibbous after full, waning_crescent
        after last_quarter). None before the first listed date or after the last."""
        if not self.phases or day < self.phases[0][0] or day > self.phases[-1][0]:
            return None
        found = self.phases[bisect_right(self.phases, day, key=lambda p: p[0]) - 1]
        return found[1] if found[0] == day else _BETWEEN[found[1]]
