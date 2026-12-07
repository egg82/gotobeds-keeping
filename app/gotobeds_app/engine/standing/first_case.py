"""A regular's first case of the season (docs/decisions/counter.md, "The front room's ordinary customers"): the first
pool visit of theirs served in a season whose outcome id alone says whether it went right (`tells`). Serving it writes
a row of `State.first_cases` keyed on the villager and the first day of that season (`season_start`), so a later serve
that season never replaces it and a season of the same name a year on is a season of its own. A `when` on `first_case`
reads it as `right`, `wrong` or `none`, and a news line names what was given by its `given` fill."""

from dataclasses import replace

from ..content import Visit
from ..passing.kept import Kept
from ..state import State
from ..world import Diagnosis, World

FIRST_CASE_STATES = ("right", "wrong", "none")
"""How a villager's first pool case of this season went: its reply met the real problem, it did not, or none is served."""


def tells(case: Diagnosis, visit: Visit) -> bool:
    """Whether `visit`'s outcome id alone says it went right: every outcome whose reply meets the real problem is one only
    single-condition remedies lead to."""
    return all(case.treats_one(o) for o, r in visit.on_outcome.items() if r.meets == "real_problem")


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


def note_first_case(state: State, world: World, visit: Visit, outcome: str) -> State:
    """`state` with `visit` written as its villager's first case of the season, when it is a pool visit that `tells`, its
    reply is authored and none is written yet."""
    pool = world.content.customers
    start = season_start(world, state.day)
    if start is None or visit.case is None or pool is None or visit.id not in pool.visits or outcome not in visit.on_outcome:
        return state
    if not tells(world.cases[visit.case], visit) or _written(state, visit.villager, start) is not None:
        return state
    return replace(state, first_cases=(*state.first_cases, (visit.villager, start, visit.id)))


def _written(state: State, villager: str, start: int) -> str | None:
    return next((v for who, at, v in state.first_cases if who == villager and at == start), None)


def _first(state: State, world: World, villager: str) -> tuple[Visit, str] | None:
    """The villager's first case of this season and the remedy given at it, or None."""
    start = season_start(world, state.day)
    at = None if start is None else _written(state, villager, start)
    visit = world.content.visit_by_id.get(at or "")
    remedy = next((r for v, _, r in reversed(state.diagnosed) if v == at), None)
    return None if visit is None or visit.case is None or remedy is None else (visit, remedy)


def first_case(state: State, world: World, villager: str) -> str:
    """How `villager`'s first pool case of this season went, one of `FIRST_CASE_STATES`."""
    found = _first(state, world, villager)
    if found is None:
        return "none"
    visit, remedy = found
    reply = visit.on_outcome.get(world.cases[visit.case or ""].outcomes().get(remedy, ""))
    return "right" if reply is not None and reply.meets == "real_problem" else "wrong"


def given(state: State, world: World, villager: str) -> str | None:
    """The name of what was given at `villager`'s first pool case of this season, as the case's table names it; None
    before one is served."""
    found = _first(state, world, villager)
    return None if found is None else world.cases[found[0].case or ""].name(found[1])
