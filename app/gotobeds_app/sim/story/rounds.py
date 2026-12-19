"""The ordinary customers' rounds (docs/decisions/counter.md, "The front room's ordinary customers"): within a season no
villager comes twice while another with visits left who could have come that slot has not come once, and no visit comes
again while the season's pool holds one not yet seen. `Rounds` takes each slot's customers in the order they come, counts
a draw that jumped the round and a visit that came again too soon, and reads out how far apart the villagers with visits
left stand. While the season holds a visit not yet seen, a villager whose visits left have all been seen has none left,
as the draw has it (`engine/counter/customers.py`). A pinned visit on its day is no draw: it takes no turn, is not seen,
and its villager is in the slot it comes in; in its pinned season it is never a visit left, and in another it is an
ordinary one."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field

from gotobeds_app.engine import World, asks_wrong, away_on, off_on
from gotobeds_app.engine.counter.draw_away import barred_on


@dataclass
class Rounds:
    came: dict[str, Counter[str]] = field(default_factory=dict[str, Counter[str]])
    """Per season, the customers each villager has brought."""
    used: dict[str, set[str]] = field(default_factory=dict[str, set[str]])
    """Per season, the visits the draw has used: those that came, and on a day of wrong asks every one a villager who came
    asks right, which that day's draw may have passed over."""
    seen: set[str] = field(default_factory=set[str])
    """Every visit that has come, in any season."""
    passed: dict[str, set[str]] = field(default_factory=dict[str, set[str]])
    """Per season, the villagers who were behind at a draw and away that slot: the lag the days away explain."""
    spread: dict[str, int] = field(default_factory=dict[str, int])
    """Per season, the most customers one villager with visits left has brought, less the fewest, as of the last customer."""
    spread_clear: dict[str, int] = field(default_factory=dict[str, int])
    """The same, leaving out the villagers in `passed`."""
    jumped: int = 0
    """Draws of a villager who had already come more often than another with visits left who could have come."""
    repeated: int = 0
    """Visits that came again while the season's pool held one neither seen nor used."""

    def slot(self, world: World, season: str, day: int, visits: Sequence[str], held: frozenset[int] | None = None,
             kept_off: frozenset[tuple[str, int, int]] = frozenset()) -> None:
        """Take the ordinary customers `visits` that came in one slot of `day`, in `season`; `held` is the pool entries whose
        `when` holds (None: all), since an entry that cannot come that day is not one the draw could have taken."""
        content, pool = world.content, world.content.customers
        if pool is None:
            return
        problems: dict[str, tuple[str, ...]] = {}
        off = off_on(world, day, held)
        pinned = {v for d, v in pool.pinned.items() if world.calendar.facts(d).season == season}
        for c in (c for c in pool.of(season) if c.visit not in off and c.visit not in pinned):
            problems[content.visit_by_id[c.visit].villager] = (*problems.get(content.visit_by_id[c.visit].villager, ()), c.visit)
        played = content.played_by_day.get(day)
        wrong = played is not None and played.customers_ask == "wrong"
        away = away_on(content, day, tuple(problems), problems, wrong) | barred_on(kept_off, day)
        came, used = self.came.setdefault(season, Counter[str]()), self.used.setdefault(season, set[str]())
        passed = self.passed.setdefault(season, set[str]())
        here = set[str]()
        for visit in visits:
            who = content.visit_by_id[visit].villager
            if visit == pool.pinned.get(day):
                here.add(who)
                continue
            left = self._left(problems, used)
            self.repeated += visit in self.seen and any(left[u] - self.seen for u in left)
            owed = {u for u in problems if u != who and left[u] and came[u] < came[who]}
            self.jumped += any(u not in away and u not in here for u in owed)
            passed |= owed & away
            here.add(who)
            came[who] += 1
            used |= {visit} | ({x for x in problems[who] if not asks_wrong(content.visit_by_id[x])} if wrong else set[str]())
            self.seen.add(visit)
        left = self._left(problems, used)
        self.spread[season] = _gap([came[u] for u in left if left[u]])
        self.spread_clear[season] = _gap([came[u] for u in left if left[u] and u not in passed])

    def _left(self, problems: dict[str, tuple[str, ...]], used: set[str]) -> dict[str, set[str]]:
        """Each villager's visits left: those not used and, while any visit left is unseen, not seen."""
        left = {u: set(xs) - used for u, xs in problems.items()}
        fresh = any(xs - self.seen for xs in left.values())
        return {u: xs - self.seen for u, xs in left.items()} if fresh else left


def _gap(counts: list[int]) -> int:
    return max(counts) - min(counts) if counts else 0
