"""The cart's lots (docs/decisions/trade.md, "The cart's lots turn in a fixed order"): which of a calendar event's
sourcings come on a day, worked out from the calendar and the content's rotation (`content/kinds/lots.py`), never rolled.
A pure function of the world and the day, so a lot the calendar or a needs line names on a day is on the cart that day.

- `on_cart(world, event, day)`: the ids of `event`'s sourcings that come on `day`, in the load's order; empty when the
  event does not hold that day. With no rotation for the event, every one of its sourcings, in content order.
- `cart_days(world, ingredient, first, last)`: the days from `first` through `last` on which a lot brings `ingredient`."""

from ..content import Sourcing
from ..passing.kept import Kept
from ..world import World

_ordinals = Kept[str, dict[int, int]]()


def _holds(world: World, event: str, day: int) -> bool:
    return any(m.id == event for m in world.calendar.facts(day).events)


def _unheld(world: World, day: int) -> bool:
    played = world.content.played_by_day.get(day)
    return played is not None and not played.event_hold


def _ordinal(world: World, event: str, day: int) -> int:
    """How many days from day 1 through `day` the event holds on, not counting a day marked `event_hold: false`, less one:
    the nth day it comes is n - 1."""
    kept = _ordinals.of(world.content, world.calendar)
    got = kept.get(event)
    if got is None or day not in got:
        got = dict(got or {})
        n, start = (max(got.values()) + 1, max(got) + 1) if got else (0, 1)
        for d in range(start, day + 1):
            if _holds(world, event, d) and not _unheld(world, d):
                got[d] = n
                n += 1
            else:
                got[d] = n - 1
        kept[event] = got
    return got[day]


_loads = Kept[tuple[str, int], tuple[str, ...]]()


def on_cart(world: World, event: str, day: int) -> tuple[str, ...]:
    kept = _loads.of(world.content, world.calendar)
    if (event, day) not in kept:
        kept[event, day] = _on_cart(world, event, day)
    return kept[event, day]


def _on_cart(world: World, event: str, day: int) -> tuple[str, ...]:
    if day < 1 or not _holds(world, event, day):
        return ()
    lots = world.content.lots
    if lots is None or lots.event != event:
        return tuple(s.id for s in world.content.sourcing if s.supply.kind == "event" and s.supply.ref == event)
    if lots.unheld and _unheld(world, day):
        return lots.unheld
    loads = lots.seasons.get(world.calendar.facts(day).season or "", ())
    return loads[_ordinal(world, event, day) % len(loads)] if loads else ()


def lots_on(world: World, day: int) -> tuple[Sourcing, ...]:
    """Every event sourcing on the cart on `day`, the events in calendar order, each load in its order."""
    by_id = {s.id: s for s in world.content.sourcing}
    return tuple(by_id[x] for e in world.calendar.events for x in on_cart(world, e.id, day) if x in by_id)


def cart_days(world: World, ingredient: str, first: int, last: int) -> tuple[int, ...]:
    return tuple(d for d in range(max(first, 1), last + 1) if any(ingredient in (x for x, _ in s.brings) for s in lots_on(world, d)))
