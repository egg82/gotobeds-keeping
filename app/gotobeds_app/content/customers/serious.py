"""Serious cases (docs/decisions/counter.md, "A serious case let down is echoed by its ailment"): a case marked `serious`
is one a pool visit comes with, since only a pool visit let down is echoed, and a `pool` condition's `ailment` is one its
villager can be let down with.

- `not_pool` at `cases.<case id>.serious` for a serious case no pool visit has.
- `unknown_id` at `scenes[i].when.ailment` (`when[j]` in a list) for an ailment no serious pool visit of that villager's
  leaves standing.
- `no_serious_echo` at `customers.serious_echoes`, detail `(villager, ailment, result)` for each serious pool visit's
  ailment missing an echo naming `left` or `missed` keyed on it, and `(villager, "", "harmed")` for a villager with a
  `harms` reply and no `harmed` echo; and `held_serious_echo` there for a held entry (`serious_held.json`) that has its
  echo now, a held entry the content does not reach is not checked. The held list only shrinks, until the lines are placed."""

import json
from collections.abc import Iterator, Mapping
from functools import cache
from pathlib import Path

from ...engine import Content, read_when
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


HELD_FILE = Path(__file__).with_name("serious_held.json")
WHERE = "customers.serious_echoes"


@cache
def shipped_held() -> frozenset[tuple[str, str, str]]:
    return frozenset((h["villager"], h["ailment"], h["result"]) for h in json.loads(HELD_FILE.read_text(encoding="utf-8"))["held"])


def _wanted(content: Content, cases: Mapping[str, Case], serious: frozenset[str]) -> frozenset[tuple[str, str, str]]:
    pool = content.customers
    if pool is None or pool.echoes is None:
        return frozenset()
    visits = [content.visit_by_id[v] for v in pool.visits]
    wanted = {(v.villager, survivors(cases[v.case], cases[v.case].truth)[0], r) for v in visits
              if v.case is not None and v.case in serious and v.case in cases for r in ("left", "missed")}
    return frozenset(wanted | {(v.villager, "", "harmed") for v in visits if any(r.harms for r in v.on_outcome.values())})


def echo_gaps(content: Content, cases: Mapping[str, Case], serious: frozenset[str]) -> frozenset[tuple[str, str, str]]:
    """The `(villager, ailment, result)` a serious or harming pool visit can end with and no scene echoes."""
    named = {(c.pool, c.ailment or "", x) for s in content.scenes if (w := read_when(content, s)) is not None
             for c in w.conditions if c.pool is not None for x in c.states}
    return _wanted(content, cases, serious) - named


def check_serious_echoes(content: Content, cases: Mapping[str, Case], serious: frozenset[str],
                         held: frozenset[tuple[str, str, str]]) -> Iterator[Problem]:
    gaps = echo_gaps(content, cases, serious)
    for gap in sorted(gaps - held):
        yield Problem(WHERE, "no_serious_echo", gap)
    for gap in sorted((held & _wanted(content, cases, serious)) - gaps):
        yield Problem(WHERE, "held_serious_echo", gap)
