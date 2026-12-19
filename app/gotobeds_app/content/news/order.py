"""The order of a villager's own news candidates (`docs/decisions/counter.md`,
"The front room's ordinary customers"): the first whose `when` holds is said, so among the candidates that wait on a season or a calendar window a
`marsh` or `thread` line comes before a `feast` line, that before an `ordinary` one, and that before a `filler` one, except that a feast line whose
days all lie inside a thread or marsh line's days, which hold more, may come first: the thread keeps days the feast
cannot take. A candidate that waits on neither (a hold, a beat), or is tagged `premise`, keeps its hand-set place and is
not compared, and neither are two whose days share none: they are never offered together.

- `news_out_of_order` at `villagers[i].news[j]` for a dated candidate whose tag ranks before the tag of an earlier dated
  one it can be offered with."""

from collections.abc import Iterator

from ...engine import Calendar, Content, News, When
from ..problem import Problem
from ..when_checks import conditions

RANK = {"marsh": 0, "thread": 0, "answer": 0, "feast": 1, "ordinary": 2, "filler": 3}


def _rank(n: News) -> int:
    return RANK.get(n.tag or "", 0)


def _dated(n: News) -> bool:
    return n.tag != "premise" and any(c.season is not None or c.calendar is not None for _, c in conditions(n.when, ""))


def _days(n: News, cal: Calendar, played: frozenset[int]) -> frozenset[int]:
    """The played days on which the candidate's season and calendar conditions all hold: no customer comes on another."""
    def holds(c: When, d: int) -> bool:
        if c.season is not None:
            return cal.facts(d).season in c.states
        if c.calendar is not None and c.within is not None:
            return cal.within(d, c.calendar, *c.within) == ("out" not in c.states)
        return True
    cs = [c for _, c in conditions(n.when, "")]
    return frozenset(d for d in played if all(holds(c, d) for c in cs))


def _inside(feast: News, thread: News, cal: Calendar, played: frozenset[int]) -> bool:
    return feast.tag == "feast" and _rank(thread) == 0 and _days(feast, cal, played) < _days(thread, cal, played)


def check_news_order(content: Content, cal: Calendar) -> Iterator[Problem]:
    """Every dated candidate that comes after a dated one of a later rank it can be offered with, in data order."""
    played = frozenset(p.day for p in content.days.played)
    for i, p in enumerate(content.villagers):
        dated = [(j, n) for j, n in enumerate(p.news) if _dated(n)]
        for k, (j, n) in enumerate(dated):
            if any(_rank(n) < _rank(m) and _days(n, cal, played) & _days(m, cal, played) and not _inside(m, n, cal, played) for _, m in dated[:k]):
                yield Problem(f"villagers[{i}].news[{j}]", "news_out_of_order")
