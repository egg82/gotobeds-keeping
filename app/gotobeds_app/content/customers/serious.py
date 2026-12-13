"""Serious cases (docs/decisions/counter.md, "A serious case let down is echoed by its ailment"): a case marked `serious`
is one a pool visit comes with, since only a pool visit let down is echoed, and a `pool` condition's `ailment` is one its
villager can be let down with.

- `not_pool` at `cases.<case id>.serious` for a serious case no pool visit has.
- `unknown_id` at `scenes[i].when.ailment` (`when[j]` in a list) for an ailment no serious pool visit of that villager's
  leaves standing."""

from collections.abc import Iterator, Mapping

from ...engine import Content
from ...minigames.diagnosis import Case, survivors
from ..problem import Problem
from ..when_checks import conditions


def check_serious(content: Content, cases: Mapping[str, Case], serious: frozenset[str]) -> Iterator[Problem]:
    pool = content.customers
    visits = [content.visit_by_id[v] for v in (pool.visits if pool is not None else ())]
    pooled = {v.case for v in visits}
    for case in sorted(serious):
        if case in cases and case not in pooled:
            yield Problem(f"cases.{case}.serious", "not_pool")
    ailing = {(v.villager, survivors(cases[v.case], cases[v.case].truth)[0]) for v in visits
              if v.case is not None and v.case in serious and v.case in cases}
    for i, s in enumerate(content.scenes):
        for at, c in conditions(s.when, f"scenes[{i}].when"):
            if c.pool is not None and c.ailment is not None and (c.pool, c.ailment) not in ailing:
                yield Problem(f"{at}.ailment", "unknown_id")
