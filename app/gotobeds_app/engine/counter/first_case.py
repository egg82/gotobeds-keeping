"""A regular's first case of the season (docs/decisions/counter.md, "The front room's ordinary customers"): the first
pool visit of theirs served in a season whose outcome id alone says whether it went right (`tells`). Serving it writes
`State.said` under `first_case:<villager>:<season>`, with the visit's id as its line; `note_said` keeps the first, so
the season's later visits never replace it. A `when` on `first_case` reads it as `right`, `wrong` or `none`, and a news
line names what was given by its `given` fill."""

from ..content import Visit
from ..state import State
from ..world import Diagnosis, World
from .said import note_said, said_at

FIRST_CASE_STATES = ("right", "wrong", "none")
"""How a villager's first pool case of this season went: its reply met the real problem, it did not, or none is served."""


def tells(case: Diagnosis, visit: Visit) -> bool:
    """Whether `visit`'s outcome id alone says it went right: every outcome whose reply meets the real problem is one only
    single-condition remedies lead to."""
    return all(case.treats_one(o) for o, r in visit.on_outcome.items() if r.meets == "real_problem")


def _key(state: State, world: World, villager: str) -> str | None:
    season = world.calendar.facts(state.day).season
    return None if season is None else f"first_case:{villager}:{season}"


def note_first_case(state: State, world: World, visit: Visit, outcome: str) -> State:
    """`state` with `visit` written as its villager's first case of the season, when it is a pool visit that `tells`, its
    reply is authored and none is written yet."""
    pool = world.content.customers
    key = _key(state, world, visit.villager)
    if key is None or visit.case is None or pool is None or visit.id not in pool.visits or outcome not in visit.on_outcome:
        return state
    return note_said(state, key, visit.id) if tells(world.cases[visit.case], visit) else state


def _first(state: State, world: World, villager: str) -> tuple[Visit, str] | None:
    """The villager's first case of this season and the remedy given at it, or None."""
    key = _key(state, world, villager)
    at = None if key is None else said_at(state, key)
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
