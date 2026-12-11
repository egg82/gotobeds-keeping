"""What letting a commission go now would do, for the page's confirm (`LetItGo`, docs/decisions/days.md, "Every played day is
worth playing"): the cost its lapse would have and the object that goes back with it."""

from pydantic import BaseModel

from .... import engine
from ...counter_views import accepted


class LetGoView(BaseModel):
    """What a `let_it_go` command naming the commission would do, offered only while it would be accepted."""

    promise_broken: bool
    """Work was promised on it, so letting it go costs the patron's trust as its lapse would; False for a lapsed stay,
    whose lapse already did."""
    ring: str | None
    """The name of the object that goes back with it, when its reply keeps one callable (`stays_until`); None otherwise."""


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
    return LetGoView(promise_broken=entry in state.ledger and entry.promised, ring=None if ring is None else names[ring])
