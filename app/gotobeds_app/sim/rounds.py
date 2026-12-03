"""The ordinary customers' rounds (docs/decisions.md, "The front room's ordinary customers"): within a season every
villager with visits left comes once before any comes twice. `Rounds` takes each customer in the order they come and
counts a draw that jumped the round, and reads out how far apart the villagers with visits left stand."""

from collections import Counter
from dataclasses import dataclass, field

from gotobeds_app.engine import World, asks_wrong


@dataclass
class Rounds:
    came: dict[str, Counter[str]] = field(default_factory=dict[str, Counter[str]])
    """Per season, the customers each villager has brought."""
    used: dict[str, Counter[str]] = field(default_factory=dict[str, Counter[str]])
    """Per season, the visits of each villager the draw has used: those that came, and on a day of wrong asks the ones a
    villager who came asks right, which that day's draw passes over."""
    spread: dict[str, int] = field(default_factory=dict[str, int])
    """Per season, the most customers one villager with visits left has brought, less the fewest, as of the last customer."""
    jumped: int = 0
    """Draws of a villager who had already come more often than another with visits left."""

    def draw(self, world: World, season: str, day: int, visit: str) -> None:
        """Take `visit`, the next customer to come in `season` on `day`."""
        pool, content = world.content.customers, world.content
        if pool is None:
            return
        bags = Counter(content.visit_by_id[c.visit].villager for c in pool.of(season))
        came, used = self.came.setdefault(season, Counter[str]()), self.used.setdefault(season, Counter[str]())
        who = content.visit_by_id[visit].villager
        self.jumped += any(came[u] < came[who] for u in bags if u != who and used[u] < bags[u])
        played = content.played_by_day.get(day)
        passed = played is not None and played.customers_ask == "wrong"
        came[who] += 1
        used[who] += 1 + (sum(not asks_wrong(content.visit_by_id[c.visit]) for c in pool.of(season)
                              if content.visit_by_id[c.visit].villager == who) if passed else 0)
        left = [came[u] for u in bags if used[u] < bags[u]]
        self.spread[season] = max(left) - min(left) if left else 0
