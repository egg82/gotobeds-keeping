"""The checks on a visit that offers another again (`Visit.second_chance_of`; docs/decisions/trust.md, "Every way and
ending has two routes"): the second is an ask visit; the first is an ask or diagnosis visit of the same villager that is
not itself a second chance. The second comes after the first's last open day, is unannounced (its own standing changes
how its `when` reads the first, so the calendar could not keep a day it showed), and waits on the first in the states of
a miss and no others, so it never comes once the first was served or turned down."""

from collections.abc import Iterator

from ...engine import Content
from ...engine.passing.stood import missed
from ..problem import Problem
from ..when_checks import last_open, placed_days

def check_second_chances(content: Content) -> tuple[Problem, ...]:
    """`unknown_id` at `visits[i].second_chance_of`; `not_a_second_chance` there when the visit is not an ask visit, or the
    first is not an ask or diagnosis visit of the same villager, or is itself a second chance, or has another;
    `second_chance_too_soon` at `visits[i]` when it is not placed after the first's last open day;
    `second_chance_unannounced` at `visits[i].unannounced` unless it is;
    `second_chance_when` at `visits[i].when` unless it waits on the first in `missed` states alone."""
    return tuple(_checks(content))


def _checks(content: Content) -> Iterator[Problem]:
    days = placed_days(content)
    by_id = {v.id: v for v in content.visits}
    for i, v in enumerate(content.visits):
        if v.second_chance_of is None:
            continue
        first = by_id.get(v.second_chance_of)
        if first is None:
            yield Problem(f"visits[{i}].second_chance_of", "unknown_id")
            continue
        if v.kind != "ask" or first.kind not in ("ask", "diagnosis") or v.villager != first.villager \
                or first.second_chance_of is not None \
                or any(x.second_chance_of == first.id and x is not v for x in content.visits):
            yield Problem(f"visits[{i}].second_chance_of", "not_a_second_chance")
        if v.id not in days or first.id not in days or days[v.id] <= last_open(content, first.id, days[first.id]):
            yield Problem(f"visits[{i}]", "second_chance_too_soon")
        conditions = v.when.conditions if v.when is not None else ()
        if not v.unannounced:
            yield Problem(f"visits[{i}].unannounced", "second_chance_unannounced")
        waits = [c for c in conditions if c.beat == first.id]
        if len(waits) != 1 or not waits[0].states or not set(waits[0].states) <= missed(first):
            yield Problem(f"visits[{i}].when", "second_chance_when")
