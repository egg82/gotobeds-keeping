"""Four moves the steered player makes for aims the counter alone does not reach (`steer.py`): a visit aimed `"unmet"`
goes by unreached as its slot ends early, and when nothing would come ahead of it there, a promise with a return scene is
held back and set aside the slot before, so its call-back comes first; a promise aimed `"let_go"` is let go once made;
and the cart lot an aimed hand-over lacks is bought on its afternoon as the stock-ahead buyer buys one
(`players/stocking.py`), the herb bed tended first when nothing the shop holds pays for it."""

from gotobeds_app.engine import (
    EndSlot, LetItGo, Make, Open, SetAside, Slot, Source, State, World, counter, makeable, placed_day, slot_beats, standing,
)
from gotobeds_app.engine.counter.let_go import reaches_counter

from ...players.stocking import buy, cart_afternoon, lacking

UNMET = "unmet"
LET_GO = "let_go"


def hold_unmet(state: State, world: World, visit: str) -> EndSlot | None:
    """The slot ended while another beat is at the counter and `visit` is still to come in it: a visit that goes before
    reaching the counter records nothing (`engine/counter/visits.py`, `Next`)."""
    at = counter(state, world)
    return EndSlot() if at is not None and at != visit and visit in reaches_counter(state, world) else None


def _day_of(world: World, visit: str) -> int | None:
    """The day `visit` is sure to come on: the played day content places it on, or the day the customer pool pins it to."""
    pool = world.content.customers
    pinned = None if pool is None else next((d for d, v in pool.pinned.items() if v == visit), None)
    return placed_day(world.content, visit) or pinned


def _held(state: State, world: World, unmet: tuple[str, ...]) -> Open | None:
    """The promise held back for a call-back while a visit aimed `"unmet"` is still to come on the day it is sure to come
    on: the first owing a counter remedy, nothing set aside, whose visit has a return scene, due after today and no
    sooner than that day, so holding it never lets it lapse."""
    days = [d for v in unmet if standing(state, v) == UNMET and v not in state.passed
            and (d := _day_of(world, v)) is not None and d >= state.day]
    if not days:
        return None
    visits = world.content.visit_by_id
    return next((o for o in state.ledger if o.owes is not None and not o.set_aside and o.due > state.day
                 and o.due >= min(days) and visits[o.visit].returns is not None), None)


def held_back(state: State, world: World, unmet: tuple[str, ...]) -> frozenset[str]:
    """The visit of the promise `_held` keeps from being set aside or handed over, as a set the working player avoids."""
    entry = _held(state, world, unmet)
    return frozenset() if entry is None else frozenset({entry.visit})


def _next_front(state: State) -> tuple[int, Slot]:
    """The day and front-room slot the shop enters next."""
    return (state.day, Slot.AFTERNOON) if state.slot is Slot.MORNING else (state.day + 1, Slot.MORNING)


def call_ahead(state: State, world: World, unmet: tuple[str, ...]) -> SetAside | Make | None:
    """Toward a call-back ahead of a visit aimed `"unmet"`: the held promise's remedy made once the shop holds none, and,
    when the next front-room slot opens with that visit first, the remedy set aside for it now, so its villager's return
    scene comes first (`engine/slots.py`, `enter`) and the slot can end with them at the counter."""
    entry = _held(state, world, unmet)
    if entry is None:
        return None
    if state.held(entry.owes or "") == 0:
        recipe = next((r for r in makeable(state, world) if r.makes == entry.owes), None)
        return None if recipe is None else Make(recipe.id)
    beats = slot_beats(state, world, *_next_front(state))
    return SetAside(entry.visit) if beats and beats[0] in unmet else None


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
