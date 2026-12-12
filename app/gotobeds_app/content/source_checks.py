"""The load-time checks on the afternoon's sourcing (the reasons and their `where` paths: `content/__init__.py`, check 8):
what a sourcing names exists, and it brings only what the supply calendar says its supply brings, so the calendar's
shown supply and what sourcing can put in stock are one fact. Only a forager brings later, and never past the days the
calendar shows for certain, so the day it shows comes true. The cart's lots (`engine/content/kinds/lots.py`) are checked here too:
the rotation names its event's sourcings and only those, every season the calendar has a list, every sourcing of the event is
on some load, a lot takes only what the bought line can say, and its two lines exist. Bryony's picking (`engine/content/kinds/picking.py`) is checked too: it names a
calendar event and lines that exist, a window names one of its sourcing's `brings`, and only an event sourcing has windows. That
every needed input is on a cart or a route in time is `supply_checks.py`."""

from collections.abc import Iterator

from ..engine import CERTAIN_DAYS, Calendar, Content
from ..engine.content.kinds.picking import Picking
from .problem import Problem
from .when_checks import placed_days

STOCKED_KINDS = ("herb_bed", "event", "forage")
"""The supply kinds whose ingredients reach stock only by sourcing."""


def check_sourcing(content: Content, calendar: Calendar) -> Iterator[Problem]:
    ingredients = {x.id: x for x in content.ingredients}
    remedies = {x.id for x in content.remedies}
    events = {e.id for e in calendar.events}
    villagers = {v.id for v in content.villagers}
    for i, s in enumerate(content.sourcing):
        w = f"sourcing[{i}]"
        if s.supply.ref not in (events if s.supply.kind == "event" else villagers | {None}):
            yield Problem(f"{w}.from", "unknown_id")
        if s.arrives_in_days > 0 and s.supply.kind != "forage":
            yield Problem(f"{w}.arrives_in_days", "not_forage")
        elif s.arrives_in_days > CERTAIN_DAYS:
            yield Problem(f"{w}.arrives_in_days", "past_certain_days")
        for x, _ in s.brings:
            ing = ingredients.get(x)
            if ing is None:
                yield Problem(f"{w}.brings.{x}", "unknown_id")
            elif s.supply not in ing.supplies:
                yield Problem(f"{w}.brings.{x}", "not_supplied_by")
        yield from (Problem(f"{w}.wants[{j}]", "unknown_id") for j, r in enumerate(s.wants)
                    if r not in remedies and r not in ingredients)
    if not content.sourcing:
        return
    for i, ing in enumerate(content.ingredients):
        for j, supply in enumerate(ing.supplies):
            if supply.kind in STOCKED_KINDS and not any(s.supply == supply and any(x == ing.id for x, _ in s.brings)
                                                        for s in content.sourcing):
                yield Problem(f"ingredients[{i}].from[{j}]", "no_sourcing")


def lots_lines(content: Content) -> list[tuple[str, tuple[str, ...], set[str]]]:
    """The lots' lines as `checks.py` counts who says what: both in the shop's voice."""
    lots = content.lots
    return [] if lots is None else [("lots.bought", (lots.bought,), set[str]()), ("lots.unbought", (lots.unbought,), set[str]()),
                              ("lots.unbought_some", (lots.unbought_some,), set[str]()),
                              ("lots.needs", (lots.needs,), set[str]()), ("lots.missed", (lots.missed,), set[str]())]


def check_lots(content: Content, calendar: Calendar) -> Iterator[Problem]:
    lots = content.lots
    if lots is None:
        return
    if lots.event not in {e.id for e in calendar.events}:
        yield Problem("lots.event", "unknown_id")
    lines = {x.id for x in content.lines}
    yield from (Problem(f"lots.unheld[{j}]", "unknown_id") for j, x in enumerate(lots.unheld) if x not in {s.id for s in content.sourcing})
    yield from (Problem(f"lots.{k}", "unknown_id") for k, x in (("bought", lots.bought), ("unbought", lots.unbought), ("unbought_some", lots.unbought_some), ("needs", lots.needs), ("missed", lots.missed)) if x not in lines)
    carted = {s.id: s for s in content.sourcing if s.supply.kind == "event" and s.supply.ref == lots.event}
    for season, loads in lots.seasons.items():
        if season not in {s.id for s in calendar.seasons}:
            yield Problem(f"lots.seasons.{season}", "unknown_id")
        for i, load in enumerate(loads):
            yield from (Problem(f"lots.seasons.{season}[{i}][{j}]", "unknown_id") for j, x in enumerate(load) if x not in carted)
    yield from (Problem(f"lots.seasons.{s.id}", "no_loads") for s in calendar.seasons if s.id not in lots.seasons)
    loaded = {x for loads in lots.seasons.values() for load in loads for x in load} | set(lots.unheld)
    for i, s in enumerate(content.sourcing):
        if s.id in carted and s.id not in loaded:
            yield Problem(f"sourcing[{i}]", "never_on_cart")
        if s.id in carted:
            yield from (Problem(f"sourcing[{i}].wants[{j}]", "unsaid_payment") for j, w in enumerate(s.wants) if w not in lots.said)


LINES = ("prompt", "prompt_wary", "walked", "walked_wary")


def picking_lines(content: Content) -> list[tuple[str, tuple[str, ...], set[str]]]:
    """The picking's lines as `checks.py` counts who says what: all in the shop's voice."""
    picking = content.picking
    return [] if picking is None else [(f"picking.{k}", (getattr(picking, k),), set[str]()) for k in LINES]


def check_picking(content: Content, calendar: Calendar) -> Iterator[Problem]:
    for i, s in enumerate(content.sourcing):
        brought = {x for x, _ in s.brings}
        for x, _, _ in s.windows:
            if s.supply.kind != "event":
                yield Problem(f"sourcing[{i}].windows", "not_event")
                break
            if x not in brought:
                yield Problem(f"sourcing[{i}].windows.{x}", "not_brought")
    picking = content.picking
    if picking is None:
        return
    if picking.event not in {e.id for e in calendar.events}:
        yield Problem("picking.event", "unknown_id")
    lines = {x.id for x in content.lines}
    yield from (Problem(f"picking.{k}", "unknown_id") for k in LINES if getattr(picking, k) not in lines)
    yield from _walks_shown(content, calendar, picking)


def _walks_shown(content: Content, calendar: Calendar, picking: Picking) -> Iterator[Problem]:
    """`walk_shown` at `picking.closed`: a walk already shown certain still happens (docs/decisions/principles.md, "Every
    shown number comes true"), so no picking day falls from the day a beat asking the keeping that ties the walker is placed
    through `CERTAIN_DAYS` after it: the day it closes walks first shows only walks it closes."""
    days = placed_days(content)
    askers = {c.asked for c in picking.closed.conditions if c.asked is not None}
    for v in content.visits:
        if days.get(v.id) is not None and any(r.asker in askers for r in v.on_outcome.values()):
            if any(calendar.within(d, picking.event, 0, 0) for d in range(days[v.id], days[v.id] + CERTAIN_DAYS + 1)):
                yield Problem("picking.closed", "walk_shown")
