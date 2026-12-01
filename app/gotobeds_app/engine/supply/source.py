"""Sourcing in the afternoon without leaving the shop (the design doc's "Sourcing without leaving"; the story bible's
"Where your stock comes from"; docs/decisions.md, "Time is spent, never raced"): one command per content `sourcing`,
costing its stated hours, paid in kind from stock, bringing its ingredients into stock. It makes the supply calendar's
shown supplies real: the herb bed's plants and what a calendar event (the carter) brings reach stock only this way.

`Source(sourcing)` refusals, checked in this order (a refusal changes nothing):

- `unknown_sourcing`: no sourcing has that id.
- `wrong_slot`: sourcing is the afternoon's; the morning is the counter's and the night the back room's.
- `not_today`: its supply does not come today: an `"event"` sourcing comes only on a day its calendar event holds;
  a `"herb_bed"` one comes every day.
- `bad_hours`, `slot_closed`, `not_enough_hours`: its `hours` refused as a `Wait` of that many would be.
- `not_in_stock`: it `wants` a counter remedy and the shop holds none of them.

Otherwise it spends `hours`, takes one of the first `wants` remedy the shop holds (none when `wants` is empty) and puts
each `brings` (ingredient, count) in stock.

`offers(state, world)` is every sourcing whose supply comes now, each with what it would take and the refusal code or
None; `sourceable(state, world)` the ones `Source` accepts now. `stops(state, world)`: while work is open on the ledger,
a sourcing accepted now keeps the slot from passing on its own (`passing/empty.py`), on a played day, or for one that
comes with a calendar event (a wait for the cart lands where the cart can be used). With nothing open there is
nothing to source for, so an empty ledger never stops (an arc's last afternoon passes on to its chapter skip), and the
herb bed alone never stops a day the story does not fill: a small thing never earns a day (docs/decisions.md, "Every
played day is worth playing"). It keys on the sourcing's `supply.kind` field."""

from dataclasses import dataclass

from ..commands import Source
from ..content import Sourcing
from ..day import Slot
from ..errors import Refused
from ..slots import spend
from ..state import State
from ..stock import put, take
from ..world import World

SOURCING_SLOT = Slot.AFTERNOON


@dataclass(frozen=True)
class Offer:
    """A sourcing whose supply comes now, and what `Source` naming it would do."""
    sourcing: Sourcing
    takes: str | None
    """The counter remedy it would take from stock: the first of `wants` the shop holds; None when it wants nothing or
    the shop holds none of them."""
    refused: str | None
    """The refusal code `Source` would give now, or None when it would be accepted."""


def _comes(state: State, world: World, sourcing: Sourcing) -> bool:
    if sourcing.supply.kind == "herb_bed":
        return True
    return any(m.id == sourcing.supply.ref for m in world.calendar.facts(state.day).events)


def price(state: State, sourcing: Sourcing) -> str | None:
    """The first of `sourcing.wants` the shop holds, or None."""
    return next((r for r in sourcing.wants if state.held(r) > 0), None)


def source(state: State, world: World, command: Source) -> State:
    sourcing = next((s for s in world.content.sourcing if s.id == command.sourcing), None)
    if sourcing is None:
        raise Refused("unknown_sourcing")
    if state.slot is not SOURCING_SLOT:
        raise Refused("wrong_slot")
    if not _comes(state, world, sourcing):
        raise Refused("not_today")
    after = spend(state, world.calendar, sourcing.hours)
    paid = price(state, sourcing)
    if sourcing.wants and paid is None:
        raise Refused("not_in_stock")
    if paid is not None:
        after = take(after, ((paid, 1),))
    return put(after, sourcing.brings)


def _refusal(state: State, world: World, sourcing: Sourcing) -> str | None:
    try:
        source(state, world, Source(sourcing.id))
    except Refused as refused:
        return refused.reason
    return None


def offers(state: State, world: World) -> tuple[Offer, ...]:
    """Every sourcing whose supply comes today, in content order, while it is the afternoon; empty in any other slot."""
    if state.slot is not SOURCING_SLOT:
        return ()
    return tuple(Offer(s, price(state, s), _refusal(state, world, s))
                 for s in world.content.sourcing if _comes(state, world, s))


def sourceable(state: State, world: World) -> tuple[Sourcing, ...]:
    """The sourcings `Source` would accept now, in content order."""
    return tuple(o.sourcing for o in offers(state, world) if o.refused is None)


def stops(state: State, world: World) -> bool:
    if not state.ledger:
        return False
    played = any(d.day == state.day for d in world.content.days.played)
    return any(played or s.supply.kind == "event" for s in sourceable(state, world))
