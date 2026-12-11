"""The load-time checks on the cart's lots (`engine/content/kinds/lots.py`; the reasons and their `where` paths:
`content/__init__.py`, check 8): the rotation names its event's sourcings and only those, every season the calendar has
a list, every sourcing of the event is on some load, a lot takes only what the bought line can say, and its two lines
exist. That every needed input is on a cart in time is `supply_checks.py`."""

from collections.abc import Iterator

from ..engine import Calendar, Content
from .problem import Problem


def lots_lines(content: Content) -> list[tuple[str, tuple[str, ...], set[str]]]:
    """The lots' lines as `checks.py` counts who says what: both in the shop's voice."""
    lots = content.lots
    return [] if lots is None else [("lots.bought", (lots.bought,), set[str]()), ("lots.unbought", (lots.unbought,), set[str]())]


def check_lots(content: Content, calendar: Calendar) -> Iterator[Problem]:
    lots = content.lots
    if lots is None:
        return
    if lots.event not in {e.id for e in calendar.events}:
        yield Problem("lots.event", "unknown_id")
    lines = {x.id for x in content.lines}
    yield from (Problem(f"lots.{k}", "unknown_id") for k, x in (("bought", lots.bought), ("unbought", lots.unbought)) if x not in lines)
    carted = {s.id: s for s in content.sourcing if s.supply.kind == "event" and s.supply.ref == lots.event}
    for season, loads in lots.seasons.items():
        if season not in {s.id for s in calendar.seasons}:
            yield Problem(f"lots.seasons.{season}", "unknown_id")
        for i, load in enumerate(loads):
            yield from (Problem(f"lots.seasons.{season}[{i}][{j}]", "unknown_id") for j, x in enumerate(load) if x not in carted)
    yield from (Problem(f"lots.seasons.{s.id}", "no_loads") for s in calendar.seasons if s.id not in lots.seasons)
    loaded = {x for loads in lots.seasons.values() for load in loads for x in load}
    for i, s in enumerate(content.sourcing):
        if s.id in carted and s.id not in loaded:
            yield Problem(f"sourcing[{i}]", "never_on_cart")
        if s.id in carted:
            yield from (Problem(f"sourcing[{i}].wants[{j}]", "unsaid_payment") for j, w in enumerate(s.wants) if w not in lots.said)
