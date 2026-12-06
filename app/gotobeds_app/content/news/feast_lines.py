"""Each regular who has news carries a feast line (`docs/story/village/almanac.md`, "News lines by season"): a candidate tagged
`feast` whose `when` has a `calendar` window, so it comes only near its feast and never on a season.

- `no_feast_line` at `villagers[i].news` for a villager with news candidates and no candidate tagged `feast` that waits on
  a `calendar` window."""

from collections.abc import Iterator

from ...engine import Content, News
from ..problem import Problem
from ..when_checks import conditions


def _is_feast_line(n: News) -> bool:
    return n.tag == "feast" and any(c.calendar is not None for _, c in conditions(n.when, ""))


def check_feast_lines(content: Content) -> Iterator[Problem]:
    """Every villager with news and no feast line, in data order."""
    for i, p in enumerate(content.villagers):
        if p.news and not any(_is_feast_line(n) for n in p.news):
            yield Problem(f"villagers[{i}].news", "no_feast_line")
