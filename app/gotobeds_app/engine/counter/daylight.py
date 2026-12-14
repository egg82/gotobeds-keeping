"""A daylight form performed at the counter (docs/decisions/workings.md, "Every working has an everyday form at the
counter"): the folk form of a night rite. A pick of the ask visit at the counter whose reply `daylight` names a form and a
case is performed, never chosen, and served as an ordinary customer's remedy is, on the spot.

`Daylight(visit, plan)`: refusals, in order: `not_here` (`visit` is not the ask visit at the counter, or no pick of it
names a daylight form), `wrong_slot` (only the morning and afternoon are the counter's), `slot_closed` and
`not_enough_hours` as a `Wait` of `customers.SERVE_HOURS` would be, then the form's own codes (`FORMS`; for a bottle,
`World.callings`' `seal`: `uncalled` (`MISS`) when the bottle catches the wrong thing, so the player tries again for
nothing, and the refusal carries the reply's `daylight.miss` line for the asker to say),
then `not_in_stock` for an ingredient the form uses up that is not held. When it works: the serve hour is spent, what the
form uses leaves stock, the case's `outcome` (a reply's key, which the content checks hold it to) is the visit's result,
the visit concludes on the reply of that key (a knot's rooted and loose ties are two replies, `Case.rooted`) (`visits.py`, `concluded`) and its beat goes behind the player. It costs no years and no
night, hangs no ring, opens no commission and records no asker: nobody is tied by it.

`FORMS` is the rules entry of each form kind: where the world keeps its cases, each a `Daylit` that performs a `plan`. A
new kind is a data row (a case and a reply naming it) plus an entry here. `daylight_pick(visit)` is the pick of `visit` that performs a form, or None; `Choose` refuses
it (`ask.py`). `binds_of(world, reply)` is what taking a reply on spends of the herb bed, shown before it is chosen."""

from collections.abc import Callable, Mapping

from ..back_room.wall import hang
from ..commands import Daylight
from ..content import Pick, Reply, Visit
from ..errors import Refused
from ..slots import spend
from ..state import State, replace
from ..stock import take
from ..world import MISS, Daylit, World
from .customers import FRONT, SERVE_HOURS
from .order import behind, counter
from .visits import concluded, meet, visit_of

FORMS: dict[str, Callable[[World], Mapping[str, Daylit]]] = {"bottle": lambda world: world.callings,
                                                              "knot": lambda world: world.knots,
                                                              "smoke": lambda world: world.smokes}
"""Each form kind's cases in the world, by case id."""


def daylight_pick(visit: Visit) -> Pick | None:
    """The pick of ask visit `visit` whose reply performs a daylight form, or None."""
    return next((p for p in visit.picks if (r := visit.on_outcome.get(p.outcome)) is not None and r.daylight is not None),
                None)


def binds_of(world: World, reply: Reply) -> tuple[str, ...]:
    """The herb-bed plants taking `reply` on spends whatever the plan: its forgetting's bundle (`Forgetting.binds`), or the
    bundle of the daylight form it performs (`Daylit.binds`, none for a bottle or a knot); none for any other reply, and for a
    form whose case `world` does not hold."""
    if reply.forgets is not None:
        return world.forgettings[reply.forgets].binds
    form = None if reply.daylight is None else FORMS[reply.daylight.kind](world).get(reply.daylight.case)
    return () if form is None else form.binds


def perform(state: State, world: World, command: Daylight) -> State:
    visit = visit_of(world, command.visit)
    pick = None if visit is None or visit.kind != "ask" else daylight_pick(visit)
    if visit is None or pick is None or counter(state, world) != command.visit:
        raise Refused("not_here")
    if state.slot not in FRONT:
        raise Refused("wrong_slot")
    reply = visit.on_outcome[pick.outcome]
    form = reply.daylight
    assert form is not None
    after = meet(spend(state, world, SERVE_HOURS), world, visit.id)
    try:
        done = FORMS[form.kind](world)[form.case].seal(command.plan)
    except Refused as refused:
        raise Refused(refused.reason, form.miss if refused.reason == MISS else None) from None
    after = hang(take(after, tuple((i, 1) for i in done.uses)), world, visit)
    after = concluded(replace(after, results=(*after.results, (visit.id, done.outcome))), world, visit,
                      visit.on_outcome[done.outcome])
    return behind(after, state, world)


def first_daylight(state: State, world: World, kind: str) -> bool:
    """No ask visit has been concluded by a daylight form of `kind` (`"bottle"`, `"knot"` or `"smoke"`) yet: a result is a
    pick's outcome, and only a performed form's reply names a `daylight`, so a visit left or lapsed does not count. The
    first case of a form a run meets is the one its guided First is walked on."""
    for beat, result in state.results:
        visit = visit_of(world, beat)
        reply = None if visit is None else visit.on_outcome.get(result)
        if reply is not None and reply.daylight is not None and reply.daylight.kind == kind:
            return False
    return True
