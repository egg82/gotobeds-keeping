"""What letting a commission go now would do, for the page's confirm (`LetItGo`, docs/decisions/days.md, "Every played day is
worth playing"): the cost its lapse would have and the object that goes back with it."""

from pydantic import BaseModel

from .... import engine
from ....engine.passing.stood import missed, second_of
from ...counter_views import accepted
from ..items import PersonView, person
from .promised import promised_name


class LetGoView(BaseModel):
    """What a `let_it_go` command naming the commission would do, offered only while it would be accepted."""

    promise_broken: bool
    """Work was promised on it by a patron, so letting it go costs their trust as its lapse would; False for an ordinary
    customer, who moves no trust, and for a lapsed stay, whose lapse already did."""
    ordinary_customer: bool
    """The commission is an ordinary customer's (one of the pool's visits), who only goes without; the page words the
    sheet from it."""
    ring: str | None
    """The name of the object that goes back with it, when its reply keeps one callable (`stays_until`); None otherwise."""
    promise: str | None
    """The name content gives what was promised on it (the remedy, the ring); None for an ordinary customer's commission,
    a lapsed stay, and a forgetting, whose case has no name."""
    no_second_chance: PersonView | None
    """Whose second offer of this visit (`Visit.second_chance_of`) never comes once it is let go, because its result then
    is `"none"`, a state the second offer does not follow; None when it has no second offer, or follows a miss."""


def let_go_view(state: engine.State, world: engine.World, visit: str, promised_only: bool) -> LetGoView | None:
    """The view for the commission `visit`, open on the ledger or a lapsed stay; None when the command would be refused,
    or a guided First's diagnosis (days 1-2 offer only the guided action, as `declinable` does), or, with `promised_only`,
    when nothing was promised on it (it is turned down instead)."""
    guided = any(v.id == visit and v.guided for v in world.content.visits)
    if guided or not accepted(state, engine.LetItGo(visit), world):
        return None
    entry = next((o for o in (*state.ledger, *engine.stayed(state, world)) if o.visit == visit), None)
    if entry is None or (promised_only and not entry.promised):
        return None
    until = engine.stays_until(world, entry)
    ring = None if until is None else engine.stay_ring(world, visit, until)
    names = {r.id: r.name for r in world.content.rings}
    customer = engine.is_customer(world, visit)
    return LetGoView(promise_broken=entry in state.ledger and entry.promised and not customer, ordinary_customer=customer,
                     ring=None if ring is None else names[ring],
                     promise=promised_name(world, entry) if entry in state.ledger and entry.promised and not customer else None, no_second_chance=_no_second_chance(world, visit))


def _no_second_chance(world: engine.World, visit: str) -> PersonView | None:
    first = next(v for v in world.content.visits if v.id == visit)
    again = second_of(world, visit)
    if again is None or "none" in missed(first):
        return None
    return person(world.content, next(v.villager for v in world.content.visits if v.id == again))
