"""The season rule on a villager's own news (`docs/story/village/almanac.md`, "News lines by season"): from the first
season their lines name to the last, each season has at least `MIN_ORDINARY` lines tagged `ordinary`, and the `marsh`
ones never outnumber them. A line counts toward the seasons its `when` names (a `season` condition); one that names none
counts toward none.

- `too_few_ordinary` at `villagers[i].news.<season>` for a season short of `MIN_ORDINARY`.
- `marsh_outnumbers_ordinary` at `villagers[i].news.<season>` for a season with more `marsh` lines than `ordinary`."""

from collections.abc import Iterator

from ...engine import Calendar, Content, News
from ..problem import Problem
from ..when_checks import conditions

MIN_ORDINARY = 2


def _seasons(n: News) -> set[str]:
    return {s for _, c in conditions(n.when, "") if c.season is not None for s in c.states}


def check_news_seasons(content: Content, cal: Calendar) -> Iterator[Problem]:
    """Every season of every villager's own news that breaks the rule, in villager then season order."""
    order = [s.id for s in cal.seasons]
    for i, p in enumerate(content.villagers):
        named = {s for n in p.news for s in _seasons(n)} & set(order)
        if not named:
            continue
        span = order[min(order.index(s) for s in named):max(order.index(s) for s in named) + 1]
        for season in span:
            tags = [n.tag for n in p.news if season in _seasons(n)]
            if tags.count("ordinary") < MIN_ORDINARY:
                yield Problem(f"villagers[{i}].news.{season}", "too_few_ordinary")
            if tags.count("marsh") > tags.count("ordinary"):
                yield Problem(f"villagers[{i}].news.{season}", "marsh_outnumbers_ordinary")
