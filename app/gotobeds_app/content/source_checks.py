"""The load-time checks on the afternoon's sourcing (the reasons and their `where` paths: `content/__init__.py`, check 8):
what a sourcing names exists, and it brings only what the supply calendar says its supply brings, so the calendar's
shown supply and what sourcing can put in stock are one fact."""

from collections.abc import Iterator

from ..engine import Calendar, Content
from .problem import Problem

STOCKED_KINDS = ("herb_bed", "event")
"""The supply kinds whose ingredients reach stock only by sourcing."""


def check_sourcing(content: Content, calendar: Calendar) -> Iterator[Problem]:
    ingredients = {x.id: x for x in content.ingredients}
    remedies = {x.id for x in content.remedies}
    events = {e.id for e in calendar.events}
    for i, s in enumerate(content.sourcing):
        w = f"sourcing[{i}]"
        if s.supply.kind == "event" and s.supply.ref not in events:
            yield Problem(f"{w}.from", "unknown_id")
        for x, _ in s.brings:
            ing = ingredients.get(x)
            if ing is None:
                yield Problem(f"{w}.brings.{x}", "unknown_id")
            elif s.supply not in ing.supplies:
                yield Problem(f"{w}.brings.{x}", "not_supplied_by")
        yield from (Problem(f"{w}.wants[{j}]", "unknown_id") for j, r in enumerate(s.wants) if r not in remedies)
    if not content.sourcing:
        return
    for i, ing in enumerate(content.ingredients):
        for j, supply in enumerate(ing.supplies):
            if supply.kind in STOCKED_KINDS and not any(s.supply == supply and any(x == ing.id for x, _ in s.brings)
                                                        for s in content.sourcing):
                yield Problem(f"ingredients[{i}].from[{j}]", "no_sourcing")
