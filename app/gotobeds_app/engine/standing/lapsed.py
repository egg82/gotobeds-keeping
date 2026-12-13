"""Which promise of a visit lapsed (docs/decisions/counter.md, "A promise that lapsed is read from what was promised"):
the visit stands `"none"` and the reply that left it owed is known, so the one it was made to can notice it.

A diagnosis is served once, and only a serve that owes work leaves it on the ledger to lapse, so the reply is the outcome
its serve on `State.diagnosed` comes to. An ask visit let go records `"left"`, so its `"none"` is always a pick that
owed work: its only such pick, or, where several differ only in who asked (`Reply.asker`), the one whose asking
`State.asked` holds. A visit opened and never served stands `"none"` with nothing on `State.diagnosed`, and reads as no
promise. Nothing new is stored: every save already holds what this reads."""

from ..content import Visit
from ..state import State
from ..world import World
from ..passing.stood import standing

NEVER = "never"
"""The state of a `when` on `lapsed` while none of the visits it names has a promise that lapsed."""


def lapsed_promise(state: State, world: World, visit: str) -> str | None:
    """The outcome id of the reply whose promise `visit` broke by lapsing, or None while it stands any other way."""
    found = world.content.visit_by_id.get(visit)
    if found is None or standing(state, visit) != "none":
        return None
    if found.kind == "ask":
        return _ask_pick(state, found)
    served = next(((c, r) for v, c, r in reversed(state.diagnosed) if v == visit), None)
    if served is None or found.case is None:
        return None
    outcome = world.cases[found.case].serve(*served)
    reply = found.on_outcome.get(outcome)
    return outcome if reply is not None and reply.owes_work else None


def _ask_pick(state: State, visit: Visit) -> str | None:
    owing = [o for o, r in visit.on_outcome.items() if r.owes_work]
    if len(owing) == 1:
        return owing[0]
    return next((o for o in owing if (visit.on_outcome[o].works, visit.on_outcome[o].asker) in set(state.asked)), None)


def lapse_holds(state: State, world: World, visits: tuple[str, ...], states: tuple[str, ...]) -> bool:
    """A `when` on `lapsed` holds: one of `visits` broke a promise whose outcome `states` names, or `states` names
    `NEVER` and none of them broke one."""
    broke = {o for v in visits if (o := lapsed_promise(state, world, v)) is not None}
    return bool(broke & set(states)) or (NEVER in states and not broke)
