"""A daylight form performed at the counter (docs/decisions/workings.md, "Every working has an everyday form at the
counter"): the folk form of a night rite. A pick of the ask visit at the counter whose reply `daylight` names a form and a
case is performed, never chosen, and served as an ordinary customer's remedy is, on the spot.

`Daylight(visit, plan)`: refusals, in order: `not_here` (`visit` is not the ask visit at the counter, or no pick of it
names a daylight form), `wrong_slot` (only the morning and afternoon are the counter's), `slot_closed` and
`not_enough_hours` as a `Wait` of `customers.SERVE_HOURS` would be, then the form's own codes (`FORMS`; for a bottle,
`World.callings`' `seal`: `uncalled` when the bottle catches the wrong thing, so the player tries again for nothing),
then `not_in_stock` for an ingredient the form uses up that is not held. When it works: the serve hour is spent, what the
form uses leaves stock, the case's `outcome` (the reply's key, which the content checks hold it to) is the visit's result,
the visit concludes on that reply (`visits.py`, `concluded`) and its beat goes behind the player. It costs no years and no
night, hangs no ring, opens no commission and records no asker: nobody is tied by it.

`FORMS` is the rules entry of each form kind: how `plan` is performed against the case the reply names. A new kind is a
data row plus an entry here. `daylight_pick(visit)` is the pick of `visit` that performs a form, or None; `Choose` refuses
it (`ask.py`)."""

from collections.abc import Callable
from dataclasses import replace

from ..back_room.wall import hang
from ..commands import Daylight
from ..content import Pick, Visit
from ..errors import Refused
from ..slots import spend
from ..state import State
from ..stock import take
from ..world import Called, World
from .customers import FRONT, SERVE_HOURS
from .order import behind, counter
from .visits import concluded, meet, visit_of

type Perform = Callable[[World, str, tuple[str, ...]], Called]
"""A form's rules: the case id and the plan in, what the plan caused out, or `Refused` with the form's own code."""

FORMS: dict[str, Perform] = {"bottle": lambda world, case, plan: world.callings[case].seal(plan)}


def daylight_pick(visit: Visit) -> Pick | None:
    """The pick of ask visit `visit` whose reply performs a daylight form, or None."""
    return next((p for p in visit.picks if (r := visit.on_outcome.get(p.outcome)) is not None and r.daylight is not None),
                None)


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
    done = FORMS[form.kind](world, form.case, command.plan)
    after = hang(take(after, tuple((i, 1) for i in done.uses)), world, visit)
    after = concluded(replace(after, results=(*after.results, (visit.id, done.outcome))), world, visit, reply)
    return behind(after, state, world)
