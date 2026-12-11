"""The order of a villager's own news candidates (`docs/decisions/counter.md`,
"The front room's ordinary customers"): the first whose `when` holds is said, so among the candidates that wait on a season or a calendar window a
`marsh` or `thread` line comes before a `feast` line, that before an `ordinary` one, and that before a `filler` one. A candidate that waits on neither
(a premise line, a hold, a beat) keeps its hand-set place and is not compared, and neither are two that name seasons
with none in common: they are never offered together.

- `news_out_of_order` at `villagers[i].news[j]` for a dated candidate whose tag ranks before the tag of an earlier dated
  one it can be offered with."""

from collections.abc import Iterator

from ...engine import Content, News
from ..problem import Problem
from ..when_checks import conditions

RANK = {"marsh": 0, "thread": 0, "feast": 1, "ordinary": 2, "filler": 3}


def _rank(n: News) -> int:
    return RANK.get(n.tag or "", 0)


def _dated(n: News) -> bool:
    return any(c.season is not None or c.calendar is not None for _, c in conditions(n.when, ""))


def _seasons(n: News) -> set[str] | None:
    """The seasons the candidate waits on (its season conditions all hold), or None when it names none."""
    named = [set(c.states) for _, c in conditions(n.when, "") if c.season is not None]
    return set(named[0]).intersection(*named[1:]) if named else None


def _can_meet(a: News, b: News) -> bool:
    """Whether the two can be offered on one day: unless both name seasons and the seasons share none."""
    sa, sb = _seasons(a), _seasons(b)
    return sa is None or sb is None or bool(sa & sb)


def check_news_order(content: Content) -> Iterator[Problem]:
    """Every dated candidate that comes after a dated one of a later rank it can be offered with, in data order."""
    for i, p in enumerate(content.villagers):
        dated = [(j, n) for j, n in enumerate(p.news) if _dated(n)]
        for k, (j, n) in enumerate(dated):
            if any(_rank(n) < _rank(m) and _can_meet(n, m) for _, m in dated[:k]):
                yield Problem(f"villagers[{i}].news[{j}]", "news_out_of_order")
