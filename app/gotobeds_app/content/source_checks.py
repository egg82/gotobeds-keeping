"""The load-time checks on the afternoon's sourcing (the reasons and their `where` paths: `content/__init__.py`, check 8):
what a sourcing names exists, and it brings only what the supply calendar says its supply brings, so the calendar's
shown supply and what sourcing can put in stock are one fact. Only a forager brings later, and never past the days the
calendar shows for certain, so the day it shows comes true. The cart's lots (`engine/content/kinds/lots.py`) are checked here too:
the rotation names its event's sourcings and only those, every season the calendar has a list, every sourcing of the event is
on some load, a lot takes only what the bought line can say, and its two lines exist. That every needed input is on a cart in
time is `supply_checks.py`. No binding asks more of one plant than a capped sourcing lets the shelf hold (`check_capped`)."""

from collections.abc import Iterator, Mapping

from ..engine import CERTAIN_DAYS, Calendar, Content, counted
from ..minigames import forget
from .callings import BottleCalling
from .problem import Problem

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
    """The lots' lines as `checks.py` counts who says what: all in the shop's voice."""
    return [(f"lots.{k}", (x,), set[str]()) for k, x in _lines(content)]


def _lines(content: Content) -> tuple[tuple[str, str], ...]:
    """Each line field of the lots, by key, with its line id; none without lots."""
    lots = content.lots
    return () if lots is None else (("bought", lots.bought), ("unbought_some", lots.unbought_some),
                                    ("needs", lots.needs), ("missed", lots.missed), ("missed_into", lots.missed_into), ("none_left", lots.none_left), ("squeeze", lots.squeeze),
                                    ("squeeze_many", lots.squeeze_many), ("squeeze_others", lots.squeeze_others),
                                    ("squeeze_others_many", lots.squeeze_others_many), ("needs_today", lots.needs_today), ("last", lots.last),
                                    ("unbought_last", lots.unbought_last), ("needed_too", lots.needed_too),
                                    ("needed_too_two", lots.needed_too_two), ("needed_too_others", lots.needed_too_others))


def check_lots(content: Content, calendar: Calendar) -> Iterator[Problem]:
    lots = content.lots
    if lots is None:
        return
    if lots.event not in {e.id for e in calendar.events}:
        yield Problem("lots.event", "unknown_id")
    lines = {x.id for x in content.lines}
    yield from (Problem(f"lots.unheld[{j}]", "unknown_id") for j, x in enumerate(lots.unheld) if x not in {s.id for s in content.sourcing})
    yield from (Problem(f"lots.{k}", "unknown_id") for k, x in _lines(content) if x not in lines)
    carted = {s.id: s for s in content.sourcing if s.supply.kind == "event" and s.supply.ref == lots.event}
    for season, loads in lots.seasons.items():
        if season not in {s.id for s in calendar.seasons}:
            yield Problem(f"lots.seasons.{season}", "unknown_id")
        for i, load in enumerate(loads):
            yield from (Problem(f"lots.seasons.{season}[{i}][{j}]", "unknown_id") for j, x in enumerate(load) if x not in carted)
    yield from (Problem(f"lots.seasons.{s.id}", "no_loads") for s in calendar.seasons if s.id not in lots.seasons)
    loaded = {x for loads in lots.seasons.values() for load in loads for x in load} | set(lots.unheld)
    firsts = {x.id: x.supplies[0] for x in content.ingredients if x.supplies}
    yield from (Problem(f"recipes[{i}]", "two_cart_first", (r.id,)) for i, r in enumerate(content.recipes)
                if sum(1 for x, _ in r.inputs if (s := firsts.get(x)) is not None and s.kind == "event" and s.ref == lots.event) > 1)
    for i, s in enumerate(content.sourcing):
        if s.id in carted and s.id not in loaded:
            yield Problem(f"sourcing[{i}]", "never_on_cart")
        if s.id in carted:
            yield from (Problem(f"sourcing[{i}].wants[{j}]", "unsaid_payment") for j, w in enumerate(s.wants) if w not in lots.said)


def check_capped(content: Content, callings: Mapping[str, BottleCalling], forgettings: Mapping[str, forget.Case]) -> Iterator[Problem]:
    """`past_cap` at a recipe's input, a calling's case or a forgetting, detail the ingredient, how many it binds and the
    cap, for a binding that asks more of one thing than a capped sourcing bringing it lets the shop hold."""
    bindings = [*((f"recipes[{i}].inputs.{x}", ((x, n),)) for i, r in enumerate(content.recipes) for x, n in r.inputs),
                *((f"callings[{i}]", counted(tuple(t.ingredient for t in c.case.items if t.ingredient is not None)))
                  for i, c in enumerate(callings.values())),
                *((f"forgettings.{k}", counted(f.binds)) for k, f in forgettings.items())]
    caps = [(s.cap, {x for x, _ in s.brings}) for s in content.sourcing if s.cap is not None]
    for where, binds in bindings:
        for x, n in binds:
            yield from (Problem(where, "past_cap", (x, str(n), str(cap))) for cap, plants in caps if x in plants and n > cap)
