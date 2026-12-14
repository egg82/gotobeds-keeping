"""The marsh's hold (docs/systems/engine.md, "The marsh's hold"; docs/decisions/marsh.md, "Workings stick the water mark, week
by week"): the water mark on the church door and the spread through the village, both derived from the save, never
stored, so replay gives the same answer.

The water mark. On each day of the calendar water's `read_on` event the sexton reads the landing post and chalks it.
A reading counts the workings of the nights from the reading before up to the night before it (`State.workings`): every
working but a releasing (a keeping, a renewal, a forgetting) against every releasing, whole or partial. A stay-up is not
a working. It is stuck when the workings outnumber the releasings, and then shows the number before;
otherwise it moves (and it always moves when a name was written on Ebba's list in those days, `standing/blank_list.py`) by the water's `step` for its month. Nothing carries from one week to the next. Rings a visit hangs
were worked before the save began and stick nothing. Readings before day one moved, the last of them showing the
water's `start_inches`.

The spread is the keepings in place: the rings on the wall (`State.wall`), hung by a visit or tied by the shop. It
grows with each ring hung and shrinks when one ends, released, lapsed or let go.

Content keys on bands, never the numbers (a `when` on `hold`): `SPREAD_BANDS`, `STUCK_BANDS` (for `stuck`, the run up
to the latest reading, and `longest_stuck`, the longest run of the year so far), and `NAMES_BANDS` for
how many names are written on Ebba's list, the marsh's grip loosening (a regular's milk souring keys on it), and
`CHALKED_BANDS` for how many Saturdays have been chalked since day one, and
`POST_BANDS` for where Ebba stands on the causeway (`marsh/figure.py`), which the regulars' back-door signs key on, and
`REPORT_BANDS` for the post whose report is due this morning, which each of Bryony's reports and the gauge key on, and
`FORECAST_BANDS` for whether the coming Saturday moves only because of a name just written (the line that says so), and
`SALTCOTE_BANDS` for the count Cobb has taken. The kind also reads named marsh facts such as the count, not only the water and the wall."""

from dataclasses import dataclass
from typing import Literal

from ..calendar import Calendar
from ..standing.blank_list import list_names, written_on
from ..state import State
from .posts import BACK_STEP, FAR_POST
from ..world import World

SHOWN = 4
"""Readings the door keeps chalked, one under another, so a stuck run reads as one number repeated."""
SPREAD_BANDS = (("none", 0), ("near", 1), ("wide", 3))
"""(band, the fewest keepings in place it needs), lowest first: placeholders under #64."""
STUCK_BANDS = ("moving", "one", "two", "three", "four")
"""Weeks stuck as a band: `"moving"` when the latest reading moved, then one per week, `"four"` for four or more."""
NAMES_BANDS = ("none", "one", "two", "three", "four")
"""Names written on Ebba's list, one band per count; a patron's name is written once, so four is every patron's."""
POST_BANDS = ("far", "near", "step")
"""Where Ebba stands by the workings: at the far post she starts at, partway up the causeway, or at the back step."""
REPORT_BANDS = ("none", *(str(post) for post in range(FAR_POST)))
"""The post whose report is due on a played morning, 0 the back step, or `"none"` (`figure.report_due`)."""
type Who = Literal["waiting", "passing"]
CROWD: tuple[tuple[Who, ...], ...] = (("waiting", "waiting", "waiting"), ("passing",))
"""Who is at the church door while Amos chalks, by how many readings in a row have stuck: five wait while the mark moves, two
walk past on the first still Saturday, and from the second nobody is there (docs/story/village/living-with-the-marsh.md,
"Customs")."""
CHALKED_BANDS = ("none", "one", "two", "many")
"""Saturdays chalked since day one as a band: none, one, two, `"many"` for three or more. The readings before day one are not
counted, so a line that waits on a week the mark moved waits on a real reading of the game's own."""
FORECAST_BANDS = ("none", "ahead")
"""`"ahead"` while the coming Saturday's reading moves only because of a name written this week: a keeping's preview would have
said it stays still (`forecast_moved`)."""
SALTCOTE_BANDS = ("none", "forty", "forty_one")
"""The Saltcote count Cobb has taken (`marsh/saltcote.py`): `"none"` before he counts, then 40 or 41."""
SALTCOTE_COUNTS = {None: "none", 40: "forty", 41: "forty_one"}
HOLD_BANDS = {"spread": tuple(band for band, _ in SPREAD_BANDS), "stuck": STUCK_BANDS, "longest_stuck": STUCK_BANDS, "chalked": CHALKED_BANDS,
              "names": NAMES_BANDS, "post": POST_BANDS, "report": REPORT_BANDS, "forecast": FORECAST_BANDS,
              "saltcote": SALTCOTE_BANDS}
"""What a `when` on `hold` may name, each with the bands it stands in."""


@dataclass(frozen=True)
class Reading:
    day: int
    """The game day it was chalked; 0 or below for the readings before the save began."""
    inches: int
    stuck: bool
    named: bool = False
    """The week's workings alone would have stuck it, but a name was written on Ebba's list that week, so it moved."""


@dataclass(frozen=True)
class Chalk:
    shown: tuple[Reading, ...]
    """The last `SHOWN` readings chalked on the door, oldest first; the last is the mark as it stands."""
    weeks_stuck: int
    """Readings in a row, up to the latest, that were stuck."""
    seen: bool = False
    """The shop has seen a reading of the game's own: a Saturday chalked after day one. Before that the door shows only the
    readings from before the save, and there is no last time to say."""

    @property
    def crowd(self) -> tuple[Who, ...]:
        """Each person at the door, `"waiting"` for the chalk or `"passing"` by it, none from the second still week."""
        return CROWD[self.weeks_stuck] if self.weeks_stuck < len(CROWD) else ()


def _days(calendar: Calendar, event: str, after: int, upto: int) -> list[int]:
    out: list[int] = []
    day = calendar.next_start(after, event)
    while day is not None and day <= upto:
        out.append(day)
        day = calendar.next_start(day, event)
    return out


def _week(state: State, names: frozenset[int], since: int, day: int, extra: int = 0) -> bool:
    """The reading on `day` is stuck: no name was written on the days from `since` up to the day before (`names`), and
    the workings of those nights outnumber the releasings. `extra` is one more working (1) or releasing (-1) tonight,
    for a preview."""
    return not _named(names, since, day) and _worked(state, since, day, extra)


def _named(names: frozenset[int], since: int, day: int) -> bool:
    return any(since <= d < day for d in names)


def _worked(state: State, since: int, day: int, extra: int = 0) -> bool:
    """The workings of the days from `since` up to the day before outnumber the releasings, names aside."""
    week = [kind for d, kind in state.workings if since <= d < day]
    released = week.count("releasing")
    worked = len(week) - released
    return worked + max(extra, 0) > released + max(-extra, 0)


def readings(state: State, world: World) -> tuple[Reading, ...] | None:
    """Every reading up to `state.day`, oldest first, from the `SHOWN` before day one; None when the calendar has no
    water."""
    calendar, names = world.calendar, written_on(state, world)
    water = calendar.water
    if water is None:
        return None
    before = _days(calendar, water.read_on, -7 * SHOWN, 0)
    inches = water.start_inches - sum(water.step(calendar.date_of(d).month) for d in before[1:])
    out = [Reading(before[0], inches, False)] if before else []
    since = 0
    for day in [*before[1:], *_days(calendar, water.read_on, 0, state.day)]:
        stuck = day > 0 and _week(state, names, since, day)
        if not stuck:
            inches += water.step(calendar.date_of(day).month)
        out.append(Reading(day, inches, stuck, day > 0 and _named(names, since, day) and _worked(state, since, day)))
        since = max(day, 0)
    return tuple(out)


def chalk(state: State, world: World) -> Chalk | None:
    """The water mark as it stands on `state.day`; None when the calendar has no water."""
    every = readings(state, world)
    return None if every is None else Chalk(every[-SHOWN:], _runs(every)[0], any(r.day > 0 for r in every))


def _runs(every: tuple[Reading, ...]) -> tuple[int, int]:
    """The stuck readings in a row up to the latest, and the most in a row anywhere in `every`."""
    stuck = longest = 0
    for reading in every:
        stuck = stuck + 1 if reading.stuck else 0
        longest = max(longest, stuck)
    return stuck, longest


def next_reading(state: State, world: World) -> int | None:
    """The game day of the next reading of the water mark after today; None when the calendar has no water or no reading
    comes."""
    water = world.calendar.water
    return None if water is None else world.calendar.next_start(state.day, water.read_on)


def sticks_next(state: State, world: World, working: int) -> bool | None:
    """Whether the next reading after today will be stuck if tonight brings one more working (`working` 1) or one more
    releasing (-1), given this week's so far, names included; None when the calendar has no water or no reading
    comes."""
    water = world.calendar.water
    nxt = next_reading(state, world)
    if water is None or nxt is None:
        return None
    last = _days(world.calendar, water.read_on, state.day - 7, state.day)
    return _week(state, written_on(state, world), max(last[-1], 0) if last else 0, nxt, working)


def flips_next(state: State, world: World, working: int) -> bool:
    """Tonight's working (`working` as for `sticks_next`) makes the next reading move where, as the week stands, it would
    stand still: the "will stay still" an earlier working's preview said is turned (#977). False when no reading comes."""
    return sticks_next(state, world, 0) is True and sticks_next(state, world, working) is False


def forecast_moved(state: State, world: World) -> bool:
    """The coming reading moves because of a name written since the last one, where a keeping's preview (`sticks_next`
    with one more working tonight) would have said it stays still: the week's workings outnumber its releasings without
    the name. False when no reading comes."""
    calendar = world.calendar
    water = calendar.water
    nxt = None if water is None else calendar.next_start(state.day, water.read_on)
    if water is None or nxt is None:
        return False
    last = _days(calendar, water.read_on, state.day - 7, state.day)
    since = max(last[-1], 0) if last else 0
    return _named(written_on(state, world), since, nxt) and _worked(state, since, nxt, 1)


def spread(state: State) -> int:
    """How many keepings are in place."""
    return len(state.wall)


def spread_band(state: State) -> str:
    n = spread(state)
    return [band for band, least in SPREAD_BANDS if n >= least][-1]


def stuck_band(state: State, world: World, longest: bool = False) -> str:
    """The weeks stuck up to the latest reading, or with `longest` the longest run of the year so far, as a band."""
    every = readings(state, world)
    weeks = 0 if every is None else _runs(every)[1 if longest else 0]
    return STUCK_BANDS[min(weeks, len(STUCK_BANDS) - 1)]


def hold_band(state: State, world: World, reading: str) -> str:
    """The band `reading` (a key of `HOLD_BANDS`) stands in."""
    if reading == "names":
        return NAMES_BANDS[min(len(list_names(state, world)), len(NAMES_BANDS) - 1)]
    if reading == "chalked":
        every = readings(state, world)
        return CHALKED_BANDS[min(0 if every is None else sum(1 for r in every if r.day > 0), len(CHALKED_BANDS) - 1)]
    if reading == "post":
        from .figure import post_on  # figure reads the ending, which reads `when`s, which read this
        at = post_on(state, state.day)
        return POST_BANDS[0] if at == FAR_POST else POST_BANDS[2] if at == BACK_STEP else POST_BANDS[1]
    if reading == "report":
        from .figure import report_due
        due = report_due(state, world, state.day)
        return REPORT_BANDS[0] if due is None else str(due)
    if reading == "forecast":
        return FORECAST_BANDS[int(forecast_moved(state, world))]
    if reading == "saltcote":
        from .saltcote import saltcote_counted  # saltcote reads beat_state, which reads this
        counted = saltcote_counted(state, world)
        if counted not in SALTCOTE_COUNTS:
            raise ValueError(f"the Saltcote count {counted} has no band")
        return SALTCOTE_COUNTS[counted]
    return spread_band(state) if reading == "spread" else stuck_band(state, world, reading == "longest_stuck")
