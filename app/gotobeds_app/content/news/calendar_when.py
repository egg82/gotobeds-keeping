"""The checks on a `when` that reads the calendar: today's season, today's weather, or today's place against a feast or
event (`calendar`, `within`). The calendar's facts move with the day, so a visit may not wait on one of them (as on the
hold); a news candidate may.

- `bad_value` at `<where>.season` or `<where>.weather` for a value other than `"today"`, and at `<where>.within` for a
  window that starts after it ends.
- `unknown_id` at `<where>.calendar` for a feast or event the calendar does not have.
- `unknown_state` at `<where>.is[j]` for a state that is no season id, weather id or `"none"` (season, weather) or not in
  `CALENDAR_STATES` (calendar).
- `unsettled_state` at `<where>.is[j]` on a visit's own `when`."""

from collections.abc import Iterator

from ...engine import CALENDAR_STATES, Calendar, Content, When
from ..problem import Problem
from ..when_checks import conditions, gated


def _known(c: When, cal: Calendar) -> tuple[str, ...]:
    if c.season is not None:
        return tuple(s.id for s in cal.seasons) + ("none",)
    if c.weather is not None:
        return tuple(w.id for w in cal.weather) + ("none",)
    return CALENDAR_STATES


def _one(where: str, c: When, is_visit: bool, cal: Calendar) -> Iterator[Problem]:
    for kind in ("season", "weather"):
        if getattr(c, kind) not in (None, "today"):
            yield Problem(f"{where}.{kind}", "bad_value")
    if c.calendar is not None and not cal.knows(c.calendar):
        yield Problem(f"{where}.calendar", "unknown_id")
    if c.within is not None and c.within[0] > c.within[1]:
        yield Problem(f"{where}.within", "bad_value")
    known = _known(c, cal)
    for j, x in enumerate(c.states):
        if x not in known:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def check_calendar_whens(content: Content, cal: Calendar) -> tuple[Problem, ...]:
    """Every problem with a `when` on `season`, `weather` or `calendar`, in data order."""
    return tuple(p for w, _, when, is_visit in gated(content) for at, c in conditions(when, f"{w}.when")
                 if c.season is not None or c.weather is not None or c.calendar is not None
                 for p in _one(at, c, is_visit, cal))
