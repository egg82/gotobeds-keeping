"""A regular's first case of the season (docs/decisions/counter.md, "The front room's ordinary customers"): the first
pool visit of theirs served in a season whose outcome id alone says whether it went right (`tells`). Serving it writes
a row of `State.first_cases` keyed on the villager and the first day of that season (`season_start`), so a later serve
that season never replaces it and a season of the same name a year on is a season of its own. A `when` on `first_case`
reads it as `right`, `wrong` or `none`, and a news line names what was given by its `given` fill."""

from dataclasses import replace

from ..content import Visit
from ..counter.lapsing.pool_echo import echoing
from ..state import State
from ..world import Diagnosis, World
from .season import season_start

FIRST_CASE_STATES = ("right", "wrong", "none")
"""How a villager's first pool case of this season went: its reply met the real problem, it did not, or none is served."""


def tells(case: Diagnosis, visit: Visit) -> bool:
    """Whether `visit`'s outcome id alone says it went right: every outcome whose reply meets the real problem is one only
    single-condition remedies lead to."""
    return all(case.treats_one(o) for o, r in visit.on_outcome.items() if r.met)


def note_first_case(state: State, world: World, visit: Visit, outcome: str) -> State:
    """`state` with `visit` written as its villager's first case of the season, when it is a pool visit that `tells`, its
    reply is authored, the remedy given has a dose and none is written yet."""
    pool = world.content.customers
    start = season_start(world, state.day)
    if start is None or visit.case is None or pool is None or visit.id not in pool.visits or outcome not in visit.on_outcome:
        return state
    if not tells(world.cases[visit.case], visit) or _written(state, visit.villager, start) is not None:
        return state
    if not world.cases[visit.case].has_dose(_remedy(state, visit.id) or ""):
        return state
    return replace(state, first_cases=(*state.first_cases, (visit.villager, start, visit.id)))


def _written(state: State, villager: str, start: int) -> str | None:
    return next((v for who, at, v in state.first_cases if who == villager and at == start), None)


def _remedy(state: State, visit: str | None) -> str | None:
    return next((r for v, _, r in reversed(state.diagnosed) if v == visit), None)


def _first(state: State, world: World, villager: str) -> tuple[Visit, str] | None:
    """The villager's first case of this season and the remedy given at it, or None."""
    start = season_start(world, state.day)
    at = None if start is None else _written(state, villager, start)
    visit = world.content.visit_by_id.get(at or "")
    remedy = _remedy(state, at)
    return None if visit is None or visit.case is None or remedy is None else (visit, remedy)


def first_case(state: State, world: World, villager: str) -> str:
    """How `villager`'s first pool case of this season went, one of `FIRST_CASE_STATES`; `"none"` while an echo of theirs is
    due or has shown today (`echoing`), since the line plays before the echo and says what the echo then contradicts."""
    found = _first(state, world, villager)
    if found is None or echoing(state, world, villager):
        return "none"
    visit, remedy = found
    reply = visit.on_outcome.get(world.cases[visit.case or ""].outcomes().get(remedy, ""))
    return "right" if reply is not None and reply.met else "wrong"


def given(state: State, world: World, villager: str) -> str | None:
    """What was given at `villager`'s first pool case of this season, as the case's table says it in a sentence (`said`);
    None before one is served."""
    found = _first(state, world, villager)
    return None if found is None else world.cases[found[0].case or ""].said(found[1])


def given_at(state: State, world: World, beat: str) -> str | None:
    """What was given at the diagnosis visit `beat` (what `State.diagnosed` records of it), as its case's table says it in
    a sentence (`said`); None before it is served."""
    visit = world.content.visit_by_id.get(beat)
    row = _remedy(state, beat)
    return None if visit is None or visit.case is None or row is None else world.cases[visit.case].said(row)
