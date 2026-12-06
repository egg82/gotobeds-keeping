"""An everyday bottle made up at the counter (docs/decisions/workings.md, "Every working has an everyday form at the
counter"): the folk form of the witch bottle. A pick of the ask visit at the counter whose reply `bottles` an everyday
case is sealed, never chosen, and served as an ordinary customer's remedy is, on the spot.

`Bottle(visit, layers)`: refusals, in order: `not_here` (`visit` is not the ask visit at the counter, or no pick of it
bottles a case), `wrong_slot` (only the morning and afternoon are the counter's), `slot_closed` and `not_enough_hours`
as a `Wait` of `customers.SERVE_HOURS` would be, then the case's own codes (`world.World`'s `Calling.seal`; `uncalled`
when the bottle catches the wrong thing, so the player tries again for nothing), then `not_in_stock` for an ingredient
the layers use up that is not held. When it catches: the serve hour is spent, the layers' ingredients leave stock, the
case's `outcome` (the reply's key, which the content checks hold it to) is the visit's result, the visit concludes on
that reply (`visits.py`, `concluded`) and its beat goes behind the player. It costs no years and no night, hangs no
ring, opens no commission and records no asker: nobody is tied by it.

`bottle_pick(world, visit)` is the pick of `visit` that makes up a bottle, or None; `Choose` refuses it (`ask.py`)."""

from dataclasses import replace

from ..back_room.wall import hang
from ..commands import Bottle
from ..content import Pick, Visit
from ..errors import Refused
from ..slots import spend
from ..state import State
from ..stock import take
from ..world import World
from .customers import FRONT, SERVE_HOURS
from .order import behind, counter
from .visits import concluded, meet, visit_of


def bottle_pick(visit: Visit) -> Pick | None:
    """The pick of ask visit `visit` whose reply makes up an everyday bottle, or None."""
    return next((p for p in visit.picks if (r := visit.on_outcome.get(p.outcome)) is not None and r.bottles is not None),
                None)


def make_up(state: State, world: World, command: Bottle) -> State:
    visit = visit_of(world, command.visit)
    pick = None if visit is None or visit.kind != "ask" else bottle_pick(visit)
    if visit is None or pick is None or counter(state, world) != command.visit:
        raise Refused("not_here")
    if state.slot not in FRONT:
        raise Refused("wrong_slot")
    reply = visit.on_outcome[pick.outcome]
    after = meet(spend(state, world, SERVE_HOURS), world, visit.id)
    done = world.callings[reply.bottles or ""].seal(command.layers)
    after = hang(take(after, tuple((i, 1) for i in done.uses)), world, visit)
    after = concluded(replace(after, results=(*after.results, (visit.id, done.outcome))), world, visit, reply)
    return behind(after, state, world)
