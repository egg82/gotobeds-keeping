"""No deadline leaves the player no slot to act in (docs/decisions.md, "A deadline falls where the player can act"): from
the slot a commission is taken through its due day, and through a ring's slack window, some slot its work needs is
open. The reasons and their
`where` paths: `content/__init__.py`. The simulator checks the same rule on the dates a run reaches
(`sim/deadlines.py`)."""

from collections.abc import Callable, Iterator

from ..engine import SLACK_DAYS, Calendar, Content, Slot, Visit
from .problem import Problem

YEARS = 3
"""Years of a ring's recurring date checked: the calendar's closings are dates, and a ring comes round every year."""


def acting_slots(visit: Visit) -> tuple[Slot, ...]:
    """The slots a commission of `visit` can be concluded in: serving and handing over are free in any slot, but a ring
    it owes is threaded, and a keeping it owes released, at night."""
    night = any(r.works is not None or r.releases is not None for r in visit.on_outcome.values())
    return (Slot.NIGHT,) if night else tuple(Slot)


def can_act(calendar: Calendar, start: tuple[int, Slot], last_day: int, slots: tuple[Slot, ...],
            shut: Callable[[int, Slot, str | None], bool] | None = None) -> bool:
    """Some slot of `slots` is open from `start` (a day and slot) through the end of `last_day`, in every ending the
    calendar can run (`Calendar.endings`: a closure keyed to one, such as the Nine nights', must not swallow a deadline).
    `shut(day, slot, ending)` says whether a slot is closed: the calendar's own closings by default; the simulator
    passes the engine's `is_shut`, which adds the mornings a releasing sleeps through."""
    day, first = start
    closed = shut if shut is not None else calendar.is_closed
    return all(any(not closed(d, s, ending) for d in range(day, last_day + 1) for s in slots
                   if d > day or list(Slot).index(s) >= list(Slot).index(first)) for ending in calendar.endings)


def ring_window(due: int) -> tuple[tuple[int, Slot], int]:
    """A ring's slack window as `can_act` takes it: from its due day through `SLACK_DAYS` days in all."""
    return (due, Slot.MORNING), due + SLACK_DAYS - 1


def ring_dues(calendar: Calendar, due: tuple[int, int]) -> Iterator[int]:
    """The day a ring dated month and day `due` falls due, in each of the next `YEARS` years."""
    day = 1
    for _ in range(YEARS):
        first = calendar.next_on(day, *due)
        yield first
        day = first + 1


def check_deadlines(content: Content, calendar: Calendar) -> tuple[Problem, ...]:
    """`visit_due_closed` at `visits[i].due_in_days` for a placed visit with no open acting slot from its beat's slot
    through its due day; `ring_no_open_night` at `rings[i].due` for a ring with no open night in its slack window in some
    year checked (the first is named)."""
    return tuple(_problems(content, calendar))


def _problems(content: Content, calendar: Calendar) -> Iterator[Problem]:
    placed = {b: (d.day, slot) for d in content.days.played for slot, beats in d.beats.items() for b in beats}
    for i, v in enumerate(content.visits):
        if v.due_in_days is not None and v.id in placed:
            day, slot = placed[v.id]
            if not can_act(calendar, (day, slot), day + v.due_in_days, acting_slots(v)):
                yield Problem(f"visits[{i}].due_in_days", "visit_due_closed", (str(day + v.due_in_days),))
    for i, r in enumerate(content.rings):
        shut = next((d for d in ring_dues(calendar, r.due) if not can_act(calendar, *ring_window(d), (Slot.NIGHT,))), None)
        if shut is not None:
            yield Problem(f"rings[{i}].due", "ring_no_open_night", (str(shut),))
