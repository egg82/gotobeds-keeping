"""The first day of a season's run of days (`first_case.py`, `counter/lapsing/pool_echo.py` key on it)."""

from ..passing.kept import Kept
from ..world import World


def season_start(world: World, day: int) -> int | None:
    """The first game day of the run of days, ending on `day`, that share its season (day 1 at the earliest); None on a
    day no season covers."""
    kept = _starts.of(world.calendar)
    if day not in kept:
        season = world.calendar.facts(day).season
        start = day
        while season is not None and start > 1 and world.calendar.facts(start - 1).season == season:
            start -= 1
        kept[day] = None if season is None else start
    return kept[day]


_starts = Kept[int, int | None]()
