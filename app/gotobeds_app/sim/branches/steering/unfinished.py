"""Three moves the steered player makes for aims the counter alone does not reach (`steer.py`): a visit aimed `"unmet"`
goes by unreached as its slot ends early, a promise aimed `"let_go"` is let go once made, and the cart lot an aimed
hand-over lacks is bought on its afternoon as the stock-ahead buyer buys one (`players/stocking.py`), the herb bed tended
first when nothing the shop holds pays for it."""

from gotobeds_app.engine import EndSlot, LetItGo, Source, State, World, counter
from gotobeds_app.engine.counter.let_go import reaches_counter

from ...players.stocking import buy, cart_afternoon, lacking

UNMET = "unmet"
LET_GO = "let_go"


def hold_unmet(state: State, world: World, visit: str) -> EndSlot | None:
    """The slot ended while another beat is at the counter and `visit` is still to come in it: a visit that goes before
    reaching the counter records nothing (`engine/counter/visits.py`, `Next`)."""
    at = counter(state, world)
    return EndSlot() if at is not None and at != visit and visit in reaches_counter(state, world) else None


def let_promise_go(state: State, world: World, visit: str) -> LetItGo | None:
    """`visit`'s promise let go, once it is on the ledger, nothing set aside, and the visit away from the counter."""
    entry = next((o for o in state.ledger if o.visit == visit), None)
    return LetItGo(visit) if entry is not None and entry.promised and not entry.set_aside and counter(state, world) != visit else None


def cart_toward(state: State, world: World, aims: frozenset[tuple[str, str]]) -> Source | None:
    """On a cart afternoon, the lot bringing a good that an open promise whose (visit, outcome) `aims` names lacks."""
    if not cart_afternoon(state, world):
        return None
    target = lacking(state, world, aims)
    return buy(state, world, target) if target else None
