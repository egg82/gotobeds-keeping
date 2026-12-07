"""The load-time checks on the afternoon's sourcing (the reasons and their `where` paths: `content/__init__.py`, check 8):
what a sourcing names exists, and it brings only what the supply calendar says its supply brings, so the calendar's
shown supply and what sourcing can put in stock are one fact. Only a forager brings later, and never past the days the
calendar shows for certain, so the day it shows comes true."""

from collections.abc import Iterator

from ..engine import CERTAIN_DAYS, Calendar, Content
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
