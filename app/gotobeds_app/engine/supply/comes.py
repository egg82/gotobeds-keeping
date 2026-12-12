"""Where a sourcing can happen and what it brings there: the one answer `source.py` (`Source`'s `wrong_slot`, `not_today`),
the supply calendar (`schedule.py`), the guarantee (`guarantee.py`) and the finish check (`finish.py`) all ask."""

from datetime import date

from ..content import Sourcing
from ..day import Slot
from ..passing.beat_state import holds
from ..state import State
from ..world import World
from .lots import on_cart

SOURCING_SLOT = Slot.AFTERNOON


def _in(window: tuple[tuple[int, int], tuple[int, int]], on: date) -> bool:
    return window[0] <= (on.month, on.day) <= window[1]


def brings_on(world: World, sourcing: Sourcing, day: int) -> tuple[tuple[str, int], ...]:
    """What `sourcing` brings on `day`: each of its `brings` whose window (`Sourcing.windows`) holds that date, every one it
    names no window for."""
    if not sourcing.windows:
        return sourcing.brings
    on = world.calendar.date_of(day)
    spans = {x: (a, b) for x, a, b in sourcing.windows}
    return tuple((x, n) for x, n in sourcing.brings if x not in spans or _in(spans[x], on))


def picking_closed(state: State, world: World) -> bool:
    """Bryony's walks have stopped (`kinds/picking.py`, `closed`): the same on every day from today on."""
    return world.content.picking is not None and holds(state, world, world.content.picking.closed)


def walks_closed(state: State, world: World, sourcing: Sourcing) -> bool:
    """`sourcing` is one of Bryony's routes and her walks have stopped."""
    return is_route(world, sourcing) and picking_closed(state, world)


def comes_in(world: World, sourcing: Sourcing, day: int, slot: Slot, state: State | None = None) -> bool:
    """A herb-bed or event sourcing's supply comes in `slot` on `day`: the afternoon, and for an event one a day the event
    holds it (the cart's lots, `lots.py`), with something in season (`brings_on`) and, given `state`, its walks not closed
    (`walks_closed`). A forage one comes with a visitor, so no calendar answers for it: it is True."""
    if sourcing.supply.kind == "forage":
        return True
    if slot is not SOURCING_SLOT:
        return False
    if sourcing.supply.kind == "herb_bed":
        return True
    if state is not None and walks_closed(state, world, sourcing):
        return False
    return bool(brings_on(world, sourcing, day)) and sourcing.id in on_cart(world, sourcing.supply.ref or "", day)


def is_lot(world: World, sourcing: Sourcing) -> bool:
    """`sourcing` is one of the cart's lots."""
    lots = world.content.lots
    return lots is not None and sourcing.supply.kind == "event" and sourcing.supply.ref == lots.event


def is_route(world: World, sourcing: Sourcing) -> bool:
    """`sourcing` is one of Bryony's routes."""
    picking = world.content.picking
    return picking is not None and sourcing.supply.kind == "event" and sourcing.supply.ref == picking.event
