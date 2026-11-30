"""When something holds: the one rule shape feasts and events share. A day matches if any part matches."""

from dataclasses import dataclass
from datetime import date

MonthDay = tuple[int, int]


@dataclass(frozen=True)
class When:
    weekdays: frozenset[int] = frozenset()
    """Weekday numbers, 0 for Monday: every such day."""
    yearly: tuple[tuple[MonthDay, MonthDay], ...] = ()
    """Inclusive (month, day) ranges that recur every year; a range never wraps over the new year."""
    dates: frozenset[date] = frozenset()
    """Explicit dates, for what moves."""

    def holds(self, day: date) -> bool:
        if day.weekday() in self.weekdays or day in self.dates:
            return True
        return any(start <= (day.month, day.day) <= end for start, end in self.yearly)

    def starts(self, day: date) -> bool:
        """It holds on `day` and did not hold the day before: the first day of a run."""
        return self.holds(day) and not self.holds(date.fromordinal(day.toordinal() - 1))
