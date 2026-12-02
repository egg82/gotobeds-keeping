"""The front room's ordinary customers (docs/decisions.md, "The front room's ordinary customers"): the pool's references,
that each of its visits is a plain diagnosis Chance can bring without changing progress, and that every played day's
count can be met.

- `unknown_id` at `customers.pool[i].seasons[j]` for no calendar season (a pool visit that is no visit is the placement
  check's `unknown_id`).
- `not_plain` at `customers.pool[i].visit` for a visit that is not a diagnosis, or carries anything that would put it on
  the ledger, come back, or make its draw matter: a due day, a `when`, `guided`, `hangs`, `returns`, an offer, or a reply
  that owes work, pays, asks terms, credits a patron, sets its own trust or lets go of a keeping.
- `no_customers` at `days.played[i].customers` for a day whose season has no pool to draw from (or no pool at all);
  `too_many_customers` at `days.played[i].customers.<slot>` for more than the season's pool has villagers, less those
  the day's own beats bring (`engine/counter/customers.py`, `theirs`).

A pool visit counts as placed (`content/placement/checks.py`)."""

from collections.abc import Iterator

from ...engine import Calendar, Content, Customers, Visit
from ...engine.counter.customers import theirs
from ..problem import Problem


def _plain(v: Visit) -> bool:
    replies = v.on_outcome.values()
    return (v.kind == "diagnosis" and v.due_in_days is None and v.when is None and not v.guided and not v.hangs
            and v.returns is None and not v.is_offer
            and not any(r.owes_work or r.pays or r.terms or r.credits or r.trust is not None or r.lets_go for r in replies))


def _pool(content: Content, calendar: Calendar, pool: Customers) -> Iterator[Problem]:
    seasons = {s.id for s in calendar.seasons}
    for i, c in enumerate(pool.pool):
        w = f"customers.pool[{i}]"
        visit = content.visit_by_id.get(c.visit)
        if visit is not None and not _plain(visit):
            yield Problem(f"{w}.visit", "not_plain")
        yield from (Problem(f"{w}.seasons[{j}]", "unknown_id") for j, s in enumerate(c.seasons or ()) if s not in seasons)


def check_customers(content: Content, calendar: Calendar) -> Iterator[Problem]:
    pool = content.customers
    if pool is not None:
        yield from _pool(content, calendar, pool)
    for i, d in enumerate(content.days.played):
        if not d.customers:
            continue
        season = calendar.facts(d.day).season
        here = () if pool is None else [c for c in pool.of(season) if c.visit in content.visit_by_id]
        if not here:
            yield Problem(f"days.played[{i}].customers", "no_customers")
            continue
        free = {content.visit_by_id[c.visit].villager for c in here} - theirs(content, d.day)
        yield from (Problem(f"days.played[{i}].customers.{slot.value}", "too_many_customers")
                    for slot, n in d.customers.items() if n > len(free))
