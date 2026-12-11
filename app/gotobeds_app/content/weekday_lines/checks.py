"""A line the ordinary customers' pool can say, or a villager's news, never names a weekday it can be said on
(docs/decisions/counter.md, "The front room's ordinary customers"): said on a Friday, "on Friday" reads as today, and
the draw puts a pool visit on any day with customers in its seasons.

- `pool_line_names_play_day` at `lines[i].names_weekday`, detail the weekdays, for a line that declares a weekday
  (`names_weekday`: a weekday named as one particular day, never a habit) that falls on a day with customers in the
  seasons of a pool visit saying it, or, for a villager's news line, in any season.

The field is the author's word for what the text names, and the check reads only the field; a pool line that names a
weekday and declares none is not seen here."""

from collections import defaultdict
from collections.abc import Iterator

from ...engine import Calendar, Content
from ..problem import Problem


def _customer_weekdays(content: Content, calendar: Calendar) -> dict[str, set[str]]:
    """Per season, the weekdays of the played days that bring ordinary customers."""
    out = defaultdict[str, set[str]](set)
    for d in content.days.played:
        facts = calendar.facts(d.day)
        if facts.season is not None and sum(d.customers.values()) > 0:
            out[facts.season].add(facts.weekday)
    return out


def check_weekday_lines(content: Content, calendar: Calendar) -> Iterator[Problem]:
    if content.customers is None:
        return
    weekdays = _customer_weekdays(content, calendar)
    pool = content.customers.pool
    declared = {i: x for i, x in enumerate(content.lines) if x.names_weekday}
    index = {x.id: i for i, x in declared.items()}
    clashes = defaultdict[int, set[str]](set)
    for c in pool:
        visit = content.visit_by_id.get(c.visit)
        if visit is None:
            continue
        days = set[str]().union(*(weekdays[s] for s in c.seasons or weekdays))
        for line in visit.lines:
            if line in index:
                clashes[index[line]] |= days & set(declared[index[line]].names_weekday)
    everyday = set[str]().union(*weekdays.values())
    for p in content.villagers:
        for n in p.news:
            if n.line in index:
                clashes[index[n.line]] |= everyday & set(declared[index[n.line]].names_weekday)
    for i, days in sorted(clashes.items()):
        if days:
            yield Problem(f"lines[{i}].names_weekday", "pool_line_names_play_day", tuple(sorted(days)))
