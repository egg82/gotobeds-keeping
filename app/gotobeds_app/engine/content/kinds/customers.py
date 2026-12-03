"""The front room's ordinary customers, as content (docs/decisions.md, "The front room's ordinary customers"): the pool
Chance draws who comes from, each entry a diagnosis visit, one villager with one problem. How many come on a played day
is that day's `customers` (`model_days.py`), never this file. Format, in `counter/customers.json` (an optional content
kind; without it nobody comes but the story's beats):

```
customers: {"pool": [customer, ...] (at least 1), "taught"?: working kind (the working whose first doing brings a played
            day's `customers_taught` in place of its `customers`), "source"}
customer:  {"visit": visit id (a diagnosis visit that nothing else places), "seasons"?: [calendar season id, ...]
            (at least 1; default: every season), "source"}
```

A visit listed twice is `duplicate_id` at the repeat's `visit`. What the ids name, and that each visit is plain enough to
come by chance, is checked across kinds (`content/customers/checks.py`)."""

from dataclasses import dataclass
from functools import cached_property
from typing import Any

from ...fields import Fault, at, faults_as, listed, obj, text, texts
from ..error import ContentFormatError, source


@dataclass(frozen=True)
class Customer:
    visit: str
    seasons: tuple[str, ...] | None
    """None: they may come in every season."""
    source: str


@dataclass(frozen=True)
class Customers:
    pool: tuple[Customer, ...]
    source: str
    taught: str | None = None
    """A `State.workings` kind: once one has been done, later played days count their `customers_taught`."""

    def of(self, season: str | None) -> tuple[Customer, ...]:
        """The entries that may come in `season` (None: a day no season covers), in content order."""
        return tuple(c for c in self.pool if c.seasons is None or season in c.seasons)

    @cached_property
    def visits(self) -> frozenset[str]:
        """Every visit the pool holds."""
        return frozenset(c.visit for c in self.pool)


def _customer(data: Any, where: str) -> Customer:
    o = obj(data, where, ("visit", "source"), ("seasons",))
    seasons = texts(o["seasons"], at(where, "seasons"), 1) if "seasons" in o else None
    return Customer(text(o["visit"], at(where, "visit")), seasons, source(o, where))


@faults_as(ContentFormatError)
def customers_from_data(data: Any, where: str = "") -> Customers:
    o = obj(data, where, ("pool", "source"), ("taught",))
    pw = at(where, "pool")
    pool = tuple(_customer(c, f"{pw}[{i}]") for i, c in enumerate(listed(o["pool"], pw, 1)))
    seen: set[str] = set()
    for i, c in enumerate(pool):
        if c.visit in seen:
            raise Fault(f"{pw}[{i}].visit", "duplicate_id")
        seen.add(c.visit)
    return Customers(pool, source(o, where), text(o["taught"], at(where, "taught")) if "taught" in o else None)
