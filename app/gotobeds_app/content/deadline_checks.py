"""No deadline leaves the player no slot to act in (docs/decisions/days.md, "A deadline falls where the player can
act"): from the slot a commission is taken through its due day, and through a ring's slack window, some slot its work
needs is open, an afternoon when its remedy is made from the herb bed's goods. A closure keyed to an ending (the Nine nights') is
left out: that ending resolves the deadlines inside it. The reasons and their `where` paths: `content/__init__.py`. The simulator checks the same rule on the dates a run reaches
(`sim/deadlines.py`)."""

from collections.abc import Callable, Iterator

from ..engine import SLACK_DAYS, Calendar, Content, Slot, Visit
from .problem import Problem

YEARS = 3
"""Years of a ring's recurring date checked: the calendar's closings are dates, and a ring comes round every year."""


def acting_slots(visit: Visit, content: Content) -> tuple[Slot, ...]:
    """The slots a commission of `visit` needs one of: serving and handing over are free in any slot, but a ring it owes
    is threaded, and a keeping it owes released, at night, and a remedy it hands over that a recipe makes from what the
    herb bed brings needs an afternoon to tend the bed in (a remedy set aside never lapses, so the hand-over can come
    later). A bound: stock already held is not counted."""
    if any(r.at_night for r in visit.on_outcome.values()):
        return (Slot.NIGHT,)
    herb = {x for s in content.sourcing if s.supply.kind == "herb_bed" for x, _ in s.brings}
    fed = {r.makes for r in content.recipes if any(x in herb for x, _ in r.inputs)}
    return (Slot.AFTERNOON,) if any(r.hands_over in fed for r in visit.on_outcome.values()) else tuple(Slot)


def can_act(calendar: Calendar, start: tuple[int, Slot], last_day: int, slots: tuple[Slot, ...],
            shut: Callable[[int, Slot], bool] | None = None) -> bool:
    """Some slot of `slots` is open from `start` (a day and slot) through the end of `last_day`, counting only closures
    that hold in every ending. `shut(day, slot)` says whether a slot is closed: the calendar's own closings by default;
    the simulator passes the engine's `is_shut`, which adds the mornings a releasing sleeps through."""
    day, first = start
    closed = shut if shut is not None else calendar.is_closed
    return any(not closed(d, s) for d in range(day, last_day + 1) for s in slots
               if d > day or list(Slot).index(s) >= list(Slot).index(first))


def ring_window(due: int, slack: int | None) -> tuple[tuple[int, Slot], int]:
    """A ring's slack window as `can_act` takes it: from its due day through `slack` days in all (`SLACK_DAYS` for
    None)."""
    return (due, Slot.MORNING), due + (SLACK_DAYS if slack is None else slack) - 1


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
            if not can_act(calendar, (day, slot), day + v.due_in_days, acting_slots(v, content)):
                yield Problem(f"visits[{i}].due_in_days", "visit_due_closed", (str(day + v.due_in_days),))
    for i, r in enumerate(content.rings):
        if r.due is None:
            continue
        shut = next((d for d in ring_dues(calendar, r.due) if not can_act(calendar, *ring_window(d, r.slack), (Slot.NIGHT,))), None)
        if shut is not None:
            yield Problem(f"rings[{i}].due", "ring_no_open_night", (str(shut),))
