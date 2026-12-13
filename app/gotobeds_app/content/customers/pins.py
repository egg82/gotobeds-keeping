"""A pinned pool entry (`day`) has its seat (docs/decisions/counter.md, "A promised remedy is set aside, and collected"):
the draw gives it its day's first morning seat (`engine/counter/customers.py`).

- `pin_shared` at `customers.pool[i].day` for a pin on a day an earlier entry is pinned to: one seat, two claims.
- `pin_unplayed` at `customers.pool[i].day` for a day that is not played, or brings no ordinary customer in the morning."""

from collections.abc import Iterator

from ...engine import Content, Slot, wanted
from ..problem import Problem


def check_pins(content: Content) -> Iterator[Problem]:
    pool = content.customers
    if pool is None:
        return
    claimed = set[int]()
    for i, c in enumerate(pool.pool):
        if c.day is None:
            continue
        w = f"customers.pool[{i}].day"
        played = content.played_by_day.get(c.day)
        if c.day in claimed:
            yield Problem(w, "pin_shared")
        elif played is None or wanted(content, played, Slot.MORNING) == 0:
            yield Problem(w, "pin_unplayed")
        claimed.add(c.day)
