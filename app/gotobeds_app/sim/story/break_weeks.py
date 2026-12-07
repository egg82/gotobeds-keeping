"""Every break day's week shows a mark (docs/decisions/principles.md, "Every choice leaves a mark the player can see or
hear"; design ruling on #782): a checked run that has played past a day marked `break_day` must have met a mark in that
day's ISO week. A mark is what the density check counts (`content/marks/`): a scene or visit whose `when` is one, on the
day it first came, or such a news line on the day it was said."""

from collections.abc import Iterable
from datetime import date

from gotobeds_app.content import Library
from gotobeds_app.content.marks import mark_beats, mark_news
from gotobeds_app.engine import Calendar, State

from ..readout import Readout
from ..violation import BREAK_WEEK_UNMARKED, Violation

_marks: dict[int, tuple[frozenset[str], frozenset[str]]] = {}
"""Each library's mark beats and news, by its id: the content does not change within a process."""


def _week(calendar: Calendar, day: int) -> tuple[int, int]:
    found: date = calendar.date_of(day)
    return found.isocalendar()[0], found.isocalendar()[1]


def break_days(library: Library) -> frozenset[int]:
    return frozenset(d.day for d in library.content.days.played if d.break_day)


def bare_breaks(calendar: Calendar, breaks: Iterable[int], played: Iterable[int], mark_days: Iterable[int]) -> list[int]:
    """The break days among `played` whose week holds no day of `mark_days`."""
    marked = {_week(calendar, d) for d in mark_days}
    return sorted(d for d in set(breaks) & set(played) if _week(calendar, d) not in marked)


def check_break_weeks(library: Library, readout: Readout, state: State) -> list[Violation]:
    """The break days `state` has played past whose week showed `readout`'s run no mark."""
    if id(library) not in _marks:
        _marks[id(library)] = mark_beats(library), mark_news(library)
    beats, news = _marks[id(library)]
    met = [*(d for b, d in readout.first_came.items() if b in beats), *(d for _, line, d in state.said if line in news)]
    played = [d for d in readout.played_days if d < state.day]
    bare = bare_breaks(library.calendar, break_days(library), played, met)
    return [Violation(BREAK_WEEK_UNMARKED, f"break days {bare} played in weeks with no mark")] if bare else []
