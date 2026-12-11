"""Sourcing without leaving the shop (the design doc's "Sourcing without leaving"; the story bible's "Where your stock
comes from"; docs/decisions/days.md, "Time is spent, never raced"): one command per content `sourcing`, costing its
stated hours, paid in kind from stock, bringing its ingredients into stock. It makes the supply calendar's shown
supplies real: the herb bed's plants, what a calendar event (the carter) brings and what a forager brings reach stock
only this way.

A `"herb_bed"` or `"event"` sourcing is the afternoon's. A `"forage"` one comes while a visit by its forager (the
supply's villager) is at the counter, in any slot: the player asks them for it there. Never during a guided visit: a
guided First offers nothing but its own control.

`Source(sourcing)` refusals, checked in this order (a refusal changes nothing):

- `unknown_sourcing`: no sourcing has that id.
- `wrong_slot`: a herb-bed or event sourcing outside the afternoon; the morning is the counter's and the night the
  back room's.
- `not_today`: its supply does not come now: an `"event"` sourcing comes only on a day its calendar event holds and the
  day's lots name it (`lots.py`), a
  `"herb_bed"` one every day, a `"forage"` one only while its forager's unguided visit is at the counter.
- `already_bought`: a cart lot (an event sourcing of the lots' event) that `State.bought` already holds for today.
- `bad_hours`, `slot_closed`, `not_enough_hours`: its `hours` refused as a `Wait` of that many would be.
- `not_wanted`: it names a `pays` that is not among its `wants`.
- `not_in_stock`: it `wants` a counter remedy and the shop holds none of them, or none of the `pays` it names.

Otherwise it spends `hours`, records a cart lot on `State.bought`, takes one `pays` when it names one, else one of the first `wants` remedy the shop holds
(none when `wants` is empty), and puts each `brings` (ingredient, count) in stock, at once when `arrives_in_days` is 0. Otherwise what it brings is coming:
`Coming(today + arrives_in_days, sourcing)` on `State.coming`, which the supply calendar shows on that day
(`schedule.py`) and `arrive` puts in stock as that day is entered.

`offers(state, world)` is every sourcing whose supply comes now, each with what it would take and the refusal code or
None; `sourceable(state, world)` the ones `Source` accepts now. `stops(state, world)`: while work is open on the ledger,
a sourcing accepted now keeps the slot from passing on its own (`passing/empty.py`), on a played day, or for one that
comes with a calendar event (a wait for the cart lands where the cart can be used). With nothing open, only the event
one stops, on a played day not marked `event_hold: false` (docs/decisions/trade.md, "The cart holds its afternoon");
otherwise an empty ledger never stops (an arc's last afternoon passes on to its chapter skip). On a day
the story does not fill, the herb bed stops the afternoon only while what it brings would let something owed be made
(`feeds_owed`): a small thing never earns a day, but a promise keeps its afternoon (docs/decisions/days.md, "Every
played day is worth playing"). It keys on the sourcing's `supply.kind` field."""

from dataclasses import dataclass

from ..commands import Source
from ..content import Sourcing
from ..counter.order import counter
from ..counter.visits import visit_of
from ..day import Slot
from ..errors import Refused
from ..slots import spend
from ..state import Coming, State, replace
from ..stock import put, take
from ..world import World
from ..endings.after import frozen
from .lots import on_cart
from .needs import owed_remedies, unblocks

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
    if sourcing.supply.kind == "forage":
        beat = counter(state, world)
        visit = None if beat is None else visit_of(world, beat)
        return visit is not None and visit.villager == sourcing.supply.ref and not visit.guided
    if state.slot is not SOURCING_SLOT:
        return False
    if sourcing.supply.kind == "herb_bed":
        return True
    return sourcing.id in on_cart(world, sourcing.supply.ref or "", state.day)


def price(state: State, sourcing: Sourcing, pays: str | None = None) -> str | None:
    """`pays` when it is one of `sourcing.wants` and the shop holds it; with no `pays`, the first of `sourcing.wants` the
    shop holds; else None."""
    if pays is not None:
        return pays if pays in sourcing.wants and state.held(pays) > 0 else None
    return next((r for r in sourcing.wants if state.held(r) > 0), None)


def is_lot(world: World, sourcing: Sourcing) -> bool:
    """`sourcing` is one of the cart's lots."""
    lots = world.content.lots
    return lots is not None and sourcing.supply.kind == "event" and sourcing.supply.ref == lots.event


def source(state: State, world: World, command: Source) -> State:
    sourcing = next((s for s in world.content.sourcing if s.id == command.sourcing), None)
    if sourcing is None:
        raise Refused("unknown_sourcing")
    if sourcing.supply.kind != "forage" and state.slot is not SOURCING_SLOT:
        raise Refused("wrong_slot")
    if not _comes(state, world, sourcing):
        raise Refused("not_today")
    if (sourcing.id, state.day) in state.bought:
        raise Refused("already_bought")
    after = spend(state, world, sourcing.hours)
    if command.pays is not None and command.pays not in sourcing.wants:
        raise Refused("not_wanted")
    paid = price(state, sourcing, command.pays)
    if sourcing.wants and paid is None:
        raise Refused("not_in_stock")
    if paid is not None:
        after = take(after, ((paid, 1),))
    if is_lot(world, sourcing):
        after = replace(after, bought=(*after.bought, (sourcing.id, state.day)))
    if sourcing.arrives_in_days == 0:
        return put(after, sourcing.brings)
    return replace(after, coming=(*after.coming, Coming(state.day + sourcing.arrives_in_days, sourcing.id)))


def arrive(state: State, world: World) -> State:
    """`state`, just entered on a new day, with everything coming by today put in stock in the order asked. What
    arrives today stays on `coming`, marked arrived, so today's calendar still shows it; anything from an earlier day
    is dropped."""
    brings = {s.id: s.brings for s in world.content.sourcing}
    after = state
    for c in state.coming:
        if not c.arrived and c.day <= state.day:
            after = put(after, brings[c.sourcing])
    kept = tuple(replace(c, arrived=c.day <= state.day) for c in state.coming if c.day >= state.day)
    return replace(after, coming=kept)


def _refusal(state: State, world: World, sourcing: Sourcing) -> str | None:
    try:
        source(state, world, Source(sourcing.id))
    except Refused as refused:
        return refused.reason
    return None


def offers(state: State, world: World) -> tuple[Offer, ...]:
    """Every sourcing whose supply comes now, in content order."""
    if frozen(state):
        return ()
    return tuple(Offer(s, price(state, s), _refusal(state, world, s))
                 for s in world.content.sourcing if _comes(state, world, s))


def sourceable(state: State, world: World) -> tuple[Sourcing, ...]:
    """The sourcings `Source` would accept now, in content order."""
    return tuple(o.sourcing for o in offers(state, world) if o.refused is None)


def feeds_owed(state: State, world: World, sourcing: Sourcing) -> bool:
    """What `sourcing` brings would let a recipe be made whose remedy something open is owed (`needs.py`)."""
    owed = owed_remedies(state, world)
    needed = [r for r in world.content.recipes if r.makes in owed]
    brings = frozenset(x for x, _ in sourcing.brings)
    return bool(needed) and unblocks(state, world, needed, brings, state.day)


def stops(state: State, world: World) -> bool:
    today = next((d for d in world.content.days.played if d.day == state.day), None)
    if not state.ledger:
        return today is not None and today.event_hold and any(s.supply.kind == "event" for s in sourceable(state, world))
    return any(today is not None or s.supply.kind == "event" or (s.supply.kind == "herb_bed" and feeds_owed(state, world, s))
               for s in sourceable(state, world))
