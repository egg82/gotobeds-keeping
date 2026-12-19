"""The front room's ordinary customers (docs/decisions/counter.md, "The front room's ordinary customers"): the pool's
references, that each of its visits is a plain diagnosis Chance can bring without changing progress, and that every
played day's count can be met.

- `unknown_id` at `customers.pool[i].seasons[j]` for no calendar season, at `customers.pool[i].events[j]` for no calendar
  event, and at `customers.pool[i].when` for a beat that is no visit or scene (a pool visit that is no visit is the
  placement check's `unknown_id`);
  `not_a_beat_condition` at `customers.pool[i].when` for a condition that is not on a beat, and `not_placed` for a beat no
  played day places: the draw works out each entry's first day from where its beats are placed (`engine/counter/customers.py`,
  `after_day`).
- `not_plain` at `customers.pool[i].visit` for a visit that is not a diagnosis, or carries anything that would put it on
  the ledger, come back, or make its draw matter: a due day, a `when`, `guided`, `hangs`, `returns` (bar the call-back
  scene the pool gives it), an offer, or a reply that owes night work, hands a remedy over for anything but the real problem, pays, asks terms, credits a patron, sets its own trust or lets go of a keeping.
- `no_promise_days` at `customers.promise_days` and `no_call_back` at `customers.call_back` for a pool visit that hands a
  remedy over while the pool names none, and `unknown_id` at `customers.call_back` for no line.
- `two_natures` at `customers.pool[i].visit` for a visit that wins with a remedy from Ebba's shelf (no `hands_over`) when
  another pool visit wins with the remedy of the same name owed made: one remedy has one nature everywhere.
- `no_missed_exit` at `customers.pool[i].visit` for a visit with no `missed` exit of its own: a wrong serve of a pool
  visit would otherwise leave with the served one.
- `meets_not_winner` at `customers.pool[i].visit` for a visit whose `real_problem` outcomes are not exactly the outcomes
  of its case's winning answers, since a wrong serve's exit (`missed`) keys on `meets` as the solver's verdict.
- `again_missing` at `customers.pool[i].visit` for a visit of a case family that more than one pool visit belongs to
  (the same villager, the same first request line) with no `again` line, and `again_span` for one whose `again` line does
  not point at the same pieces as its first request line: the asked span is the customer's own guess, a clue a return
  keeps (`engine/counter/customers.py`, `family`).
- `no_customers` at `days.played[i].customers` for a day whose season has no pool to draw from (or no pool at all);
  `too_many_customers` at `days.played[i].customers.<slot>` for more than the season's pool has villagers, less those the
  day's own beats bring (`engine/counter/customers.py`, `theirs`);
  `no_asked_wrong` at `days.played[i].customers_ask` for a day asking for customers who ask wrong whose season's pool
  has none (and `too_many_customers` then counts only the villagers who have one).

A pool visit counts as placed (`content/placement/checks.py`). Each villager's echoes (`echoes.py`: `no_echo`), and each
pinned entry's seat (`pins.py`: `pin_shared`, `pin_unplayed`). Then every diagnosis visit's grid, first and on a return
(`grids.py`: `grid_open`, `again_signs_missing`, `again_signs_span`), and every row naming a case family
(`family_rows.py`: `unknown_id`, `wrong_family`)."""

from collections import Counter
from collections.abc import Iterator, Mapping

from ...engine.content.kinds.customers import call_back_id
from ...engine import Calendar, Content, Customer, Customers, Visit, placed_day
from ...engine.counter.customers import family
from ...engine.counter.draw.away import asks_wrong, theirs
from ...minigames.diagnosis import Case, winners
from .echoes import check_echoes
from .pins import check_pins
from .stays_away import check_stays_away
from ..problem import Problem
from .family_rows import check_family_rows
from .grids import check_grids


def _plain(v: Visit) -> bool:
    replies = v.on_outcome.values()
    return (v.kind == "diagnosis" and v.due_in_days is None and v.when is None and not v.guided and not v.hangs
            and v.returns in (None, call_back_id(v.id)) and not v.is_offer
            and not any(r.at_night or (r.hands_over is not None and r.meets != "real_problem") or r.hours or r.pays or r.terms or r.credits or r.trust is not None or r.lets_go for r in replies))


def _verdict(v: Visit, case: Case) -> bool:
    won = {case.remedy(a.remedy).outcome for a in winners(case)}
    return won == {o for o, r in v.on_outcome.items() if r.meets == "real_problem"}


def _one_nature(content: Content, pool: Customers, cases: Mapping[str, Case]) -> Iterator[Problem]:
    """The remedies the pool's visits win with, by the name the case foot shows: one made in some entry (`hands_over`) is made
    in every entry that wins with it."""
    winning: list[tuple[int, str, bool]] = []
    for i, c in enumerate(pool.pool):
        visit = content.visit_by_id.get(c.visit)
        case = cases.get(visit.case or "") if visit is not None else None
        if visit is None or case is None:
            continue
        for remedy in case.remedies:
            reply = visit.on_outcome.get(remedy.outcome)
            if reply is not None and reply.meets == "real_problem":
                winning.append((i, remedy.name, reply.hands_over is not None))
    made = {name for _, name, owed in winning if owed}
    yield from (Problem(f"customers.pool[{i}].visit", "two_natures", (name,)) for i, name, owed in winning if name in made and not owed)


def _when(content: Content, c: Customer, w: str) -> Iterator[Problem]:
    for k in c.when.conditions if c.when else ():
        if k.beat is None:
            yield Problem(f"{w}.when", "not_a_beat_condition")
        elif k.beat not in content.visit_by_id and k.beat not in content.scene_by_id:
            yield Problem(f"{w}.when", "unknown_id")
        elif placed_day(content, k.beat) is None:
            yield Problem(f"{w}.when", "not_placed")


def _pool(content: Content, calendar: Calendar, pool: Customers, cases: Mapping[str, Case]) -> Iterator[Problem]:
    seasons = {s.id for s in calendar.seasons}
    events = {e.id for e in calendar.events}
    for i, c in enumerate(pool.pool):
        w = f"customers.pool[{i}]"
        visit = content.visit_by_id.get(c.visit)
        if visit is not None and not _plain(visit):
            yield Problem(f"{w}.visit", "not_plain")
        if visit is not None and "missed" not in visit.leaves:
            yield Problem(f"{w}.visit", "no_missed_exit")
        if visit is not None and visit.case is not None and visit.case in cases and not _verdict(visit, cases[visit.case]):
            yield Problem(f"{w}.visit", "meets_not_winner")
        yield from (Problem(f"{w}.seasons[{j}]", "unknown_id") for j, s in enumerate(c.seasons or ()) if s not in seasons)
        yield from (Problem(f"{w}.events[{j}]", "unknown_id") for j, e in enumerate(c.events or ()) if e not in events)
        yield from _when(content, c, w)


def _points(content: Content, line: str) -> set[tuple[str, str]]:
    found = next((x for x in content.lines if x.id == line), None)
    return {(p.kind, p.id) for s in (found.spans if found else ()) for p in s.points_at}


def _returns(content: Content, pool: Customers) -> Iterator[Problem]:
    sizes = Counter(family(content, c.visit) for c in pool.pool if c.visit in content.visit_by_id)
    for i, c in enumerate(pool.pool):
        visit = content.visit_by_id.get(c.visit)
        if visit is None or not visit.request:
            continue
        w = f"customers.pool[{i}].visit"
        if not visit.again:
            if sizes[family(content, c.visit)] > 1:
                yield Problem(w, "again_missing")
        elif any(_points(content, x) != _points(content, visit.request[0]) for x in visit.again):
            yield Problem(w, "again_span")


def _owing(content: Content, pool: Customers) -> Iterator[Problem]:
    owes = any(r.hands_over is not None for c in pool.pool if (v := content.visit_by_id.get(c.visit)) is not None
               for r in v.on_outcome.values())
    if owes and pool.promise_days is None:
        yield Problem("customers.promise_days", "no_promise_days")
    if owes and pool.call_back is None:
        yield Problem("customers.call_back", "no_call_back")
    if pool.call_back is not None and pool.call_back not in {x.id for x in content.lines}:
        yield Problem("customers.call_back", "unknown_id")


def check_customers(content: Content, calendar: Calendar, cases: Mapping[str, Case]) -> Iterator[Problem]:
    pool = content.customers
    if pool is not None:
        yield from _pool(content, calendar, pool, cases)
        yield from _owing(content, pool)
        yield from _one_nature(content, pool, cases)
        yield from _returns(content, pool)
        yield from check_echoes(content)
        yield from check_pins(content)
        yield from check_stays_away(content)
    yield from check_grids(content, cases)
    yield from check_family_rows(content, cases)
    for i, d in enumerate(content.days.played):
        if not d.customers:
            continue
        season = calendar.facts(d.day).season
        marks = {m.id for m in calendar.facts(d.day).events}
        here = () if pool is None else [c for c in pool.of(season) if c.visit in content.visit_by_id and c.when is None
                                        and (c.events is None or marks & set(c.events))]
        if not here:
            yield Problem(f"days.played[{i}].customers", "no_customers")
            continue
        if d.customers_ask == "wrong":
            here = [c for c in here if asks_wrong(content.visit_by_id[c.visit])]
            if not here:
                yield Problem(f"days.played[{i}].customers_ask", "no_asked_wrong")
                continue
        free = {content.visit_by_id[c.visit].villager for c in here} - theirs(content, d.day)
        yield from (Problem(f"days.played[{i}].customers.{slot.value}", "too_many_customers")
                    for slot, n in d.customers.items() if n > len(free))
