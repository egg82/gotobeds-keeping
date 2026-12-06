"""The order of a villager's own news candidates (`docs/decisions/counter.md`,
"The front room's ordinary customers"): the first whose `when` holds is said, so among the candidates that wait on a season or a calendar window a
`marsh` or `thread` line comes before a `feast` line, and that before an `ordinary` one. A candidate that waits on neither
(a premise line, a hold, a beat) keeps its hand-set place and is not compared.

- `news_out_of_order` at `villagers[i].news[j]` for a dated candidate whose tag ranks before an earlier dated one's."""

from collections.abc import Iterator

from ...engine import Content, News
from ..problem import Problem
from ..when_checks import conditions

RANK = {"marsh": 0, "thread": 0, "feast": 1, "ordinary": 2}


def _rank(n: News) -> int:
    return RANK.get(n.tag or "", 0)


def _dated(n: News) -> bool:
    return any(c.season is not None or c.calendar is not None for _, c in conditions(n.when, ""))


def check_news_order(content: Content) -> Iterator[Problem]:
    """Every dated candidate that comes after a dated one of a later rank, in data order."""
    for i, p in enumerate(content.villagers):
        reached = 0
        for j, n in enumerate(p.news):
            if not _dated(n):
                continue
            if _rank(n) < reached:
                yield Problem(f"villagers[{i}].news[{j}]", "news_out_of_order")
            reached = max(reached, _rank(n))
