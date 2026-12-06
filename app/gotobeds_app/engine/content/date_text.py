"""A game date in words, for the lines the server writes itself. The page words its dates in `client/src/counter/facts.ts`
from `DayView.years_ahead`, by the same rule: a date in a later game year says so."""

from ..calendar import DayFacts
from .book import MONTHS


def later_year(years_ahead: int) -> str:
    """What follows a date that falls in a later game year: " next year", else nothing."""
    return " next year" if years_ahead == 1 else f" in {years_ahead} years" if years_ahead > 1 else ""


def day_text(facts: DayFacts, years_ahead: int) -> str:
    """"Saturday 14 February", with " next year" after a date in the following game year (`engine.years_ahead`)."""
    return f"{facts.weekday.capitalize()} {facts.day_of_month} {MONTHS[facts.month - 1]}{later_year(years_ahead)}"
