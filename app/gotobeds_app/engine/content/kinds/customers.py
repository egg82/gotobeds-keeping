"""The front room's ordinary customers, as content (docs/decisions/counter.md, "The front room's ordinary customers"):
the pool Chance draws who comes from, each entry a diagnosis visit, one villager with one problem. How many come on a
played day is that day's `customers` (`model_days.py`), less on a story day (`story_days`). Format, in `counter/customers.json` (an
optional content kind; without it nobody comes but the story's beats):

```
customers: {"pool": [customer, ...] (at least 1), "story_days"?: story_days, "recur_gap"?: int >= 1, "source"}
story_days: {"from_day": int >= 1, "customers": {"morning"?: int >= 1, "afternoon"?: int >= 1}} (from that day on, a played
            day that places a story visit brings at most this many ordinary customers in each slot listed)
customer:  {"visit": visit id (a diagnosis visit that nothing else places), "seasons"?: [calendar season id, ...]
            (at least 1; default: every season), "events"?: [calendar event id, ...] (at least 1; default: every day: the
            entry comes only on days one of them falls), "when"?: a `when` of beat conditions only (the entry comes
            only on days after the latest day those beats are placed, and while they stand so: `engine/counter/customers.py`),
            "source"}
```

`recur_gap` (optional): the days a villager's case family (their visits that open on the same first request line) waits
before it comes again; the draw passes over a family that came sooner (`engine/counter/customers.py`).

A visit listed twice is `duplicate_id` at the repeat's `visit`. What the ids name, and that each visit is plain enough to
come by chance, is checked across kinds (`content/customers/checks.py`)."""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from ...day import Slot
from ...fields import Fault, at, count, faults_as, listed, mapping, obj, text, texts
from ..error import ContentFormatError, source
from ..model_when import When
from ..parse_visits import when_from_data


@dataclass(frozen=True)
class Customer:
    visit: str
    seasons: tuple[str, ...] | None
    """None: they may come in every season."""
    source: str
    events: tuple[str, ...] | None = None
    """None: they may come on any day; else only on days one of these calendar events falls."""
    when: When | None = None
    """None: nothing waits on the save; else beat conditions only, each beat placed on a played day."""


@dataclass(frozen=True)
class StoryDays:
    from_day: int
    customers: Mapping[Slot, int]
    """The most ordinary customers a story day brings in each slot listed."""


@dataclass(frozen=True)
class Customers:
    pool: tuple[Customer, ...]
    source: str
    story_days: StoryDays | None = None
    recur_gap: int | None = None
    """Days before a villager's case family may come again; None: no wait."""

    def of(self, season: str | None) -> tuple[Customer, ...]:
        """The entries that may come in `season` (None: a day no season covers), in content order."""
        return tuple(c for c in self.pool if c.seasons is None or season in c.seasons)

    @cached_property
    def visits(self) -> frozenset[str]:
        """Every visit the pool holds."""
        return frozenset(c.visit for c in self.pool)


def _story_days(data: Any, where: str) -> StoryDays:
    o = obj(data, where, ("from_day", "customers"))
    cw = at(where, "customers")
    per = mapping(o["customers"], cw)
    if not per:
        raise Fault(cw, "empty")
    slots = {Slot(s): count(n, at(cw, s)) for s, n in per.items() if s in ("morning", "afternoon")}
    if len(slots) != len(per):
        raise Fault(cw, "unknown_slot")
    return StoryDays(count(o["from_day"], at(where, "from_day")), slots)


def _customer(data: Any, where: str) -> Customer:
    o = obj(data, where, ("visit", "source"), ("seasons", "events", "when"))
    seasons = texts(o["seasons"], at(where, "seasons"), 1) if "seasons" in o else None
    events = texts(o["events"], at(where, "events"), 1) if "events" in o else None
    when = when_from_data(o["when"], at(where, "when")) if "when" in o else None
    return Customer(text(o["visit"], at(where, "visit")), seasons, source(o, where), events, when)


@faults_as(ContentFormatError)
def customers_from_data(data: Any, where: str = "") -> Customers:
    o = obj(data, where, ("pool", "source"), ("story_days", "recur_gap"))
    pw = at(where, "pool")
    pool = tuple(_customer(c, f"{pw}[{i}]") for i, c in enumerate(listed(o["pool"], pw, 1)))
    seen: set[str] = set()
    for i, c in enumerate(pool):
        if c.visit in seen:
            raise Fault(f"{pw}[{i}].visit", "duplicate_id")
        seen.add(c.visit)
    story = _story_days(o["story_days"], at(where, "story_days")) if "story_days" in o else None
    gap = count(o["recur_gap"], at(where, "recur_gap")) if "recur_gap" in o else None
    return Customers(pool, source(o, where), story, gap)
