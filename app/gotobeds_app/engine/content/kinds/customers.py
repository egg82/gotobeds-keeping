"""The front room's ordinary customers, as content (docs/decisions/counter.md, "The front room's ordinary customers"):
the pool Chance draws who comes from, each entry a diagnosis visit, one villager with one problem. How many come on a
played day is that day's `customers` (`model_days.py`), less on a story day (`story_days`). Format, in `counter/customers.json` (an
optional content kind; without it nobody comes but the story's beats):

```
customers: {"pool": [customer, ...] (at least 1), "story_days"?: story_days, "recur_gap"?: int >= 1, "promise_days"?: int >= 1,
             "call_back"?: line id, "echoes"?: echoes, "source"}
echoes:    {"from_day": int >= 1, "per_day": int >= 1, "per_season": int >= 1, "hold": int >= 1} (the rates of the echoes of a pool visit
            that ended without its remedy: `engine/counter/lapsing/pool_echo.py`)
story_days: {"from_day": int >= 1, "customers": {"morning"?: int >= 1, "afternoon"?: int >= 1}} (from that day on, a played
            day that places a story visit brings at most this many ordinary customers in each slot listed)
customer:  {"visit": visit id (a diagnosis visit that nothing else places), "seasons"?: [calendar season id, ...]
            (at least 1; default: every season), "events"?: [calendar event id, ...] (at least 1; default: every day: the
            entry comes only on days one of them falls), "when"?: a `when` of beat conditions only (the entry comes
            only on days after the latest day those beats are placed, and while they stand so: `engine/counter/customers.py`),
            "day"?: int >= 1 (the entry is pinned: it takes that played day's first morning seat and is never drawn
            on another day in its pinned season), "source"}
```

`recur_gap` (optional): the days a villager's case family (their visits that open on the same first request line) waits
before it comes again; the draw passes over a family that came sooner (`engine/counter/customers.py`).

`promise_days` (optional): the days a remedy a pool visit owes falls due in, read by `due_of` only when a serve owes (a
pool visit carries no `due_in_days` of its own, which would put a customer let go on the ledger). `call_back` (optional): the
line of the scene every pool visit that owes a remedy gets as its `returns`, one per visit (`<visit>_calls_back`, cast the
visit's villager), built as the content is read (`with_call_backs`). Both are required once a pool visit hands a remedy over
(`content/customers/checks.py`).

A visit listed twice is `duplicate_id` at the repeat's `visit`. What the ids name, and that each visit is plain enough to
come by chance, is checked across kinds (`content/customers/checks.py`)."""

from collections.abc import Mapping
from dataclasses import dataclass
from functools import cached_property
from typing import Any

from ...day import Slot
from dataclasses import replace

from ...fields import Fault, at, count, faults_as, listed, mapping, obj, text, texts
from ..error import ContentFormatError, source
from ..model_when import When
from ..model import Visit
from ..model_days import Scene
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
    day: int | None = None
    """None: drawn by Chance; else pinned to this played day's first morning seat and never drawn on another day in its
    pinned season."""


@dataclass(frozen=True)
class StoryDays:
    from_day: int
    customers: Mapping[Slot, int]
    """The most ordinary customers a story day brings in each slot listed."""


@dataclass(frozen=True)
class PoolEchoes:
    """How often a pool visit that ended without its remedy is echoed (`counter/lapsing/pool_echo.py`): never before day
    `from_day`, at most `per_day` echoes a played day, and at most `per_season` of one result per villager a season; one
    with no room on its first day waits at most `hold` played days more."""
    from_day: int
    per_day: int
    per_season: int
    hold: int


@dataclass(frozen=True)
class Customers:
    pool: tuple[Customer, ...]
    source: str
    story_days: StoryDays | None = None
    recur_gap: int | None = None
    """Days before a villager's case family may come again; None: no wait."""
    promise_days: int | None = None
    """Days a remedy a pool visit owes falls due in; None: a pool visit owes none."""
    call_back: str | None = None
    """The line of the scene a villager calls back for the remedy set aside for them; None: a pool visit owes none."""
    echoes: PoolEchoes | None = None
    """The rates of the pool's echoes; None: no pool echo comes."""

    def of(self, season: str | None) -> tuple[Customer, ...]:
        """The entries that may come in `season` (None: a day no season covers), in content order."""
        return tuple(c for c in self.pool if c.seasons is None or season in c.seasons)

    @cached_property
    def visits(self) -> frozenset[str]:
        """Every visit the pool holds."""
        return frozenset(c.visit for c in self.pool)

    @cached_property
    def pinned(self) -> Mapping[int, str]:
        """Each pinned entry's visit by its day; two pins on one day keep the first (`content/customers/pins.py` reports it)."""
        out = dict[int, str]()
        for c in self.pool:
            if c.day is not None:
                out.setdefault(c.day, c.visit)
        return out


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
    o = obj(data, where, ("visit", "source"), ("seasons", "events", "when", "day"))
    seasons = texts(o["seasons"], at(where, "seasons"), 1) if "seasons" in o else None
    events = texts(o["events"], at(where, "events"), 1) if "events" in o else None
    when = when_from_data(o["when"], at(where, "when")) if "when" in o else None
    day = count(o["day"], at(where, "day")) if "day" in o else None
    return Customer(text(o["visit"], at(where, "visit")), seasons, source(o, where), events, when, day)


@faults_as(ContentFormatError)
def customers_from_data(data: Any, where: str = "") -> Customers:
    o = obj(data, where, ("pool", "source"), ("story_days", "recur_gap", "promise_days", "call_back", "echoes"))
    pw = at(where, "pool")
    pool = tuple(_customer(c, f"{pw}[{i}]") for i, c in enumerate(listed(o["pool"], pw, 1)))
    seen: set[str] = set()
    for i, c in enumerate(pool):
        if c.visit in seen:
            raise Fault(f"{pw}[{i}].visit", "duplicate_id")
        seen.add(c.visit)
    story = _story_days(o["story_days"], at(where, "story_days")) if "story_days" in o else None
    gap = count(o["recur_gap"], at(where, "recur_gap")) if "recur_gap" in o else None
    promise = count(o["promise_days"], at(where, "promise_days")) if "promise_days" in o else None
    back = text(o["call_back"], at(where, "call_back")) if "call_back" in o else None
    echoes = _echoes(o["echoes"], at(where, "echoes")) if "echoes" in o else None
    return Customers(pool, source(o, where), story, gap, promise, back, echoes)


def _echoes(data: Any, where: str) -> PoolEchoes:
    keys = ("from_day", "per_day", "per_season", "hold")
    o = obj(data, where, keys)
    return PoolEchoes(*(count(o[k], at(where, k)) for k in keys))


def call_back_id(visit: str) -> str:
    return f"{visit}_calls_back"


def with_call_backs(pool: Customers | None, visits: tuple[Visit, ...], scenes: tuple[Scene, ...]) -> tuple[tuple[Visit, ...], tuple[Scene, ...]]:
    """The visits and scenes with each pool visit that hands a remedy over given its call-back scene as `returns`: the
    pool's one line in a scene of its own, since a return scene belongs to one visit and its villager; repeatable, since two
    villagers may call back on one day and say the one line."""
    if pool is None or pool.call_back is None:
        return visits, scenes
    owing = [v for v in visits if v.id in pool.visits and any(r.hands_over is not None for r in v.on_outcome.values())]
    made = {v.id for v in owing}
    return (tuple(replace(v, returns=call_back_id(v.id)) if v.id in made else v for v in visits),
            (*scenes, *(Scene(call_back_id(v.id), (v.villager,), (pool.call_back,), "draft", repeatable=True) for v in owing)))
