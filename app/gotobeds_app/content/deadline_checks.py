"""No deadline falls where the player cannot act (docs/decisions.md, "A deadline falls where the player can act"): a
commission's due day, and a ring's last slack day, must leave the slot its work is done in open. The reasons and their
`where` paths: `content/__init__.py`. The simulator checks the same rule on the dates a run reaches
(`sim/deadlines.py`)."""

from collections.abc import Iterator

from ..engine import SLACK_DAYS, Calendar, Content, Slot, Visit
from .problem import Problem

YEARS = 3
"""Years of a ring's recurring date checked: the calendar's closings are dates, and a ring comes round every year."""


def acting_slots(visit: Visit) -> tuple[Slot, ...]:
    """The slots a commission of `visit` can be concluded in: serving and handing over are free in any slot, but a ring
    it owes is threaded at night."""
    return (Slot.NIGHT,) if any(r.works is not None for r in visit.on_outcome.values()) else tuple(Slot)


def closed_through(calendar: Calendar, day: int, slots: tuple[Slot, ...]) -> bool:
    """Every one of `slots` is closed on `day`."""
    return all(calendar.is_closed(day, s) for s in slots)


def ring_last_days(calendar: Calendar, due: tuple[int, int]) -> Iterator[int]:
    """The last slack day of a ring due on month and day `due`, in each of the next `YEARS` years."""
    day = 1
    for _ in range(YEARS):
        first = calendar.next_on(day, *due)
        yield first + SLACK_DAYS - 1
        day = first + 1


def check_deadlines(content: Content, calendar: Calendar) -> tuple[Problem, ...]:
    """`visit_due_closed` at `visits[i].due_in_days` for a placed visit whose due day closes every slot its work is done
    in; `ring_last_day_closed` at `rings[i].due` for a ring whose last slack day is a closed night in some year checked (the first is named)."""
    return tuple(_problems(content, calendar))


def _problems(content: Content, calendar: Calendar) -> Iterator[Problem]:
    placed = {b: d.day for d in content.days.played for beats in d.beats.values() for b in beats}
    for i, v in enumerate(content.visits):
        if v.due_in_days is not None and v.id in placed:
            day = placed[v.id] + v.due_in_days
            if closed_through(calendar, day, acting_slots(v)):
                yield Problem(f"visits[{i}].due_in_days", "visit_due_closed", (str(day),))
    for i, r in enumerate(content.rings):
        shut = next((d for d in ring_last_days(calendar, r.due) if closed_through(calendar, d, (Slot.NIGHT,))), None)
        if shut is not None:
            yield Problem(f"rings[{i}].due", "ring_last_day_closed", (str(shut),))
