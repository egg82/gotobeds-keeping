"""Where a sourcing can happen: the one answer `source.py` (`Source`'s `wrong_slot`, `not_today`) and the finish check
(`finish.py`) both ask."""

from ..content import Sourcing
from ..day import Slot
from ..world import World
from .lots import on_cart

SOURCING_SLOT = Slot.AFTERNOON


def comes_in(world: World, sourcing: Sourcing, day: int, slot: Slot) -> bool:
    """A herb-bed or event sourcing's supply comes in `slot` on `day`: the afternoon, and for an event one a day the cart holds
    it. A forage one comes with a visitor, so no calendar answers for it: it is True."""
    if sourcing.supply.kind == "forage":
        return True
    if slot is not SOURCING_SLOT:
        return False
    if sourcing.supply.kind == "herb_bed":
        return True
    return sourcing.id in on_cart(world, sourcing.supply.ref or "", day)


def is_lot(world: World, sourcing: Sourcing) -> bool:
    """`sourcing` is one of the cart's lots."""
    lots = world.content.lots
    return lots is not None and sourcing.supply.kind == "event" and sourcing.supply.ref == lots.event
