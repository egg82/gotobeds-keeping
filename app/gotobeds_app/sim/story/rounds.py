"""The ordinary customers' rounds (docs/decisions/counter.md, "The front room's ordinary customers"): within a season no
villager comes twice while another with visits left who could have come that slot has not come once. `Rounds` takes each
slot's customers in the order they come and counts a draw that jumped the round, and reads out how far apart the
villagers with visits left stand."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

from gotobeds_app.engine import World, asks_wrong, away_on


@dataclass
class Rounds:
    came: dict[str, Counter[str]] = field(default_factory=dict[str, Counter[str]])
    """Per season, the customers each villager has brought."""
    used: dict[str, Counter[str]] = field(default_factory=dict[str, Counter[str]])
    """Per season, the visits of each villager the draw has used: those that came, and on a day of wrong asks the ones a
    villager who came asks right, which that day's draw passes over."""
    passed: dict[str, set[str]] = field(default_factory=dict[str, set[str]])
    """Per season, the villagers who were behind at a draw and away that slot: the lag the days away explain."""
    spread: dict[str, int] = field(default_factory=dict[str, int])
    """Per season, the most customers one villager with visits left has brought, less the fewest, as of the last customer."""
    spread_clear: dict[str, int] = field(default_factory=dict[str, int])
    """The same, leaving out the villagers in `passed`."""
    jumped: int = 0
    """Draws of a villager who had already come more often than another with visits left who could have come."""

    def slot(self, world: World, season: str, day: int, visits: Sequence[str]) -> None:
        """Take the ordinary customers `visits` that came in one slot of `day`, in `season`."""
        content, pool = world.content, world.content.customers
        if pool is None:
            return
        problems: dict[str, tuple[str, ...]] = {}
        for c in pool.of(season):
            problems[content.visit_by_id[c.visit].villager] = (*problems.get(content.visit_by_id[c.visit].villager, ()), c.visit)
        played = content.played_by_day.get(day)
        wrong = played is not None and played.customers_ask == "wrong"
        away = away_on(content, day, tuple(problems), problems, wrong)
        came, used = self.came.setdefault(season, Counter[str]()), self.used.setdefault(season, Counter[str]())
        passed = self.passed.setdefault(season, set[str]())
        here = set[str]()
        for visit in visits:
            who = content.visit_by_id[visit].villager
            owed = {u for u in problems if u != who and used[u] < len(problems[u]) and came[u] < came[who]}
            self.jumped += any(u not in away and u not in here for u in owed)
            passed |= owed & away
            here.add(who)
            came[who] += 1
            used[who] += 1 + (sum(not asks_wrong(content.visit_by_id[x]) for x in problems[who]) if wrong else 0)
        left = [u for u in problems if used[u] < len(problems[u])]
        self.spread[season] = _gap([came[u] for u in left])
        self.spread_clear[season] = _gap([came[u] for u in left if u not in passed])


def _gap(counts: list[int]) -> int:
    return max(counts) - min(counts) if counts else 0
