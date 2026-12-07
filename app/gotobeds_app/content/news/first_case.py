"""The checks on a regular's first case of the season (`engine/standing/first_case.py`, docs/decisions/counter.md, "The
front room's ordinary customers"):

- on a `when` on `first_case`: `unknown_id` at `<where>.first_case` for a villager content does not have,
  `unknown_state` at `<where>.is[j]` for a state not in `FIRST_CASE_STATES`, and, on a visit's own `when`,
  `unsettled_state`, since serving can still change it;
- `missing_first_case` at `villagers[i].news.<season>.<state>`: a villager with a line for how their first case of a
  season went, in a season one of their pool visits that `tells` may come in, has one for it going `right` and one for
  it going `wrong`, so a served case is never remembered one way and not the other. A season with no line at all is
  allowed, since in some no later visit is free to say it, and which seasons each regular covers is pinned by
  `tests/content/regulars/test_first_case.py`."""

from collections.abc import Iterator, Mapping

from ...engine import Calendar, Content, News, When
from ...engine.standing.first_case import FIRST_CASE_STATES, tells
from ...minigames.diagnosis import Case
from ..diagnosis import CaseDiagnosis
from ..problem import Problem
from ..when_checks import conditions, gated


def first_case_when(content: Content, where: str, when: When, is_visit: bool) -> Iterator[Problem]:
    if all(v.id != when.first_case for v in content.villagers):
        yield Problem(f"{where}.first_case", "unknown_id")
    for j, x in enumerate(when.states):
        if x not in FIRST_CASE_STATES:
            yield Problem(f"{where}.is[{j}]", "unknown_state")
        elif is_visit:
            yield Problem(f"{where}.is[{j}]", "unsettled_state")


def _keyed(n: News, villager: str, state: str, season: str) -> bool:
    found = [c for _, c in conditions(n.when, "")]
    return (any(c.first_case == villager and state in c.states for c in found)
            and any(c.season is not None and season in c.states for c in found))


def check_first_cases(content: Content, cases: Mapping[str, Case], cal: Calendar) -> Iterator[Problem]:
    for w, _, when, is_visit in gated(content):
        for at, c in conditions(when, f"{w}.when"):
            if c.first_case is not None:
                yield from first_case_when(content, at, c, is_visit)
    yield from _covered(content, cases, cal)


def _covered(content: Content, cases: Mapping[str, Case], cal: Calendar) -> Iterator[Problem]:
    pool = content.customers
    every = tuple(s.id for s in cal.seasons)
    for i, p in enumerate(content.villagers):
        if pool is None:
            continue
        named = {s for n in p.news for _, c in conditions(n.when, "") if c.season is not None for s in c.states
                 if any(x.first_case == p.id for _, x in conditions(n.when, ""))}
        seasons = named & {s for entry in pool.pool if (v := content.visit_by_id[entry.visit]).villager == p.id
                   and v.case is not None and tells(CaseDiagnosis(cases[v.case]), v) for s in (entry.seasons or every)}
        for season in (s for s in every if s in seasons):
            for state in ("right", "wrong"):
                if not any(_keyed(n, p.id, state, season) for n in p.news):
                    yield Problem(f"villagers[{i}].news.{season}.{state}", "missing_first_case")
