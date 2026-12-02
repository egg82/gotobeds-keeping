"""Whether every real problem was fixed with front-counter remedies and releases alone (story bible, Story tab, "Everyone
else is all right"): no keeping, calling back or forgetting was ever worked, and every patron's visit that came with a
real problem to fix concluded meeting it. A patron's visit is one by a patron, or one a real-problem reply credits to a
patron (Gran's releasing is Bryony's). A visit that never came, because the `when` it waits on never held, asks
nothing; one let go, lapsed or turned down did not meet it, unless a second offer of it (`Visit.second_chance_of`) did."""

from ..content import Visit
from ..passing.stood import stands
from ..state import State
from ..world import World

NOT_REMEDIES = ("keeping", "calling_back", "forgetting")
"""Kinds of working that cause harm rather than undo it: any one of them rules the ending out."""


def met_by(world: World, visit: Visit, result: str) -> str | None:
    """What `visit` concluding with `result` met (`Reply.meets`): a counter reply's outcome is its key; a releasing records
    its case's outcome. None for a result no reply concludes with (`"none"`, `"left"`, a keeping's outcome)."""
    reply = visit.on_outcome.get(result)
    if reply is not None and not reply.at_night:
        return reply.meets
    for r in visit.on_outcome.values():
        release = world.releases.get(r.releases or "")
        if release is not None and release.outcome == result:
            return r.meets
    return None


def _real_problem_of_patron(visit: Visit, patrons: frozenset[str]) -> bool:
    return any(r.meets == "real_problem" and (r.credits or visit.villager) in patrons for r in visit.on_outcome.values())


def fixed_everything(state: State, world: World) -> bool:
    """No harmful working was done, and every patron's visit that came with a real problem was concluded meeting it."""
    if any(kind in NOT_REMEDIES for _, kind in state.workings):
        return False
    patrons = frozenset(v.id for v in world.content.villagers if v.role == "patron")
    pinned = {o.visit for o in state.ledger}
    for visit in world.content.visits:
        if not _real_problem_of_patron(visit, patrons):
            continue
        if visit.id in pinned:
            return False
        result = stands(state, world, visit.id)
        if result != "unmet" and met_by(world, visit, result) != "real_problem":
            return False
    return True
