"""Sourcing without leaving the shop (the design doc's "Sourcing without leaving"; the story bible's "Where your stock
comes from"; docs/decisions/days.md, "Time is spent, never raced"): one command per content `sourcing`, costing its
stated hours, paid in kind from stock, bringing its ingredients into stock. It makes the supply calendar's shown
supplies real: the herb bed's plants, what a calendar event (the carter) brings and what a forager brings reach stock
only this way.

A `"herb_bed"` or `"event"` sourcing is the afternoon's. A `"forage"` one comes while a visit by its forager (the
supply's villager), or a scene of theirs that `stops_by`, is at the counter, in any slot: the player asks them for it there. Never during a guided visit: a
guided First offers nothing but its own control.

`Source(sourcing)` refusals, checked in this order (a refusal changes nothing):

- `unknown_sourcing`: no sourcing has that id.
- `wrong_slot`: a herb-bed or event sourcing outside the afternoon; the morning is the counter's and the night the
  back room's.
- `not_today`: its supply does not come now: an `"event"` sourcing comes only on a day its calendar event holds and the
  day's lots name it (`lots.py`), a
  `"herb_bed"` one every day, a `"forage"` one only while its forager's unguided visit, or a scene of theirs that `stops_by`, is at the counter.
- `already_bought`: a cart lot (an event sourcing of the lots' event) that `State.bought` already holds for today, or a
  herb bed already tended this week (`bed.py`, `tended`): its week's plants are picked.
- `bad_hours`, `slot_closed`, `not_enough_hours`: its `hours` refused as a `Wait` of that many would be.
- `not_wanted`: it names a `pays` that is not among its `wants`.
- `not_in_stock`: it `wants` a counter remedy and the shop holds none of them, or none of the `pays` it names.
- `held_for_promise`: it names no `pays`, and every one of its `wants` the shop holds is held for an open promise
  (`needs.py`, `held_for`): the engine never breaks a promise on the player's behalf. Naming it as `pays` is the
  player's own choice, which the pay picker shows before it is made.

Otherwise it spends `hours`, records a cart lot or a herb bed's tending on `State.bought`, takes one `pays` when it names one, else the first of
its `wants` the shop holds that is held for no open promise (none when `wants` is empty), and puts each `brings` (ingredient, count), a herb bed's
grown over the weeks since it was last tended (`bed.py`, `grown`), cut by its `cap` (`cap.py`), in stock, at once when `arrives_in_days` is 0. Otherwise what it brings is coming:
`Coming(today + arrives_in_days, sourcing)` on `State.coming`, which the supply calendar shows on that day
(`schedule.py`) and `arrive` puts in stock as that day is entered.

`offers(state, world)` is every sourcing whose supply comes now, each with what it would take and the refusal code or
None; `sourceable(state, world)` the ones `Source` accepts now. `stops(state, world)`: while work is open on the ledger,
a sourcing accepted now keeps the slot from passing on its own (`passing/empty.py`), on a played day, or for one that
comes with a calendar event (a wait for the cart lands where the cart can be used). With nothing open, only the event
one stops, on a played day not marked `event_hold: false` (docs/decisions/trade.md, "The cart holds its afternoon");
otherwise an empty ledger never stops (an arc's last afternoon passes on to its chapter skip). On a day
the story does not fill, the herb bed stops the afternoon only while what it brings would give owed work what it is short of, an owed remedy's
recipe or an owed forgetting's bundle (`feeds_owed`): a small thing never earns a day, but a promise keeps its afternoon (docs/decisions/days.md, "Every
played day is worth playing"). It keys on the sourcing's `supply.kind` field."""

from dataclasses import dataclass

from ..commands import Source
from ..content import Sourcing
from ..counter.order import counter
from ..counter.visits import visit_of
from ..errors import Refused
from ..passing.kept import Kept
from ..slots import spend
from ..state import Coming, State, replace
from ..stock import put, take
from ..world import World
from ..endings.after import frozen
from .bed import tended
from .cap import brought
from .comes import SOURCING_SLOT, comes_in, is_lot
from .needs import held_for, owed_inputs


@dataclass(frozen=True)
class Offer:
    """A sourcing whose supply comes now, and what `Source` naming it would do."""
    sourcing: Sourcing
    takes: str | None
    """What it would take from stock with no `pays` named: the first of `wants` the shop holds that is held for no open
    promise (`price`); None when it wants nothing or there is no such one."""
    refused: str | None
    """The refusal code `Source` would give now, or None when it would be accepted."""
    brings: tuple[tuple[str, int], ...]
    """What it would put in stock now, each of its `brings` in content order: cut by its `cap` (`cap.py`), else whole."""


def _comes(state: State, world: World, sourcing: Sourcing) -> bool:
    if sourcing.supply.kind == "forage":
        beat = counter(state, world)
        scene = world.content.scene_by_id.get(beat or "")
        if scene is not None:
            return scene.stops_by and sourcing.supply.ref in scene.cast
        visit = None if beat is None else visit_of(world, beat)
        return visit is not None and visit.villager == sourcing.supply.ref and not visit.guided
    return comes_in(world, sourcing, state.day, state.slot)


def price(state: State, world: World, sourcing: Sourcing, pays: str | None = None) -> str | None:
    """`pays` when it is one of `sourcing.wants` and the shop holds it; with no `pays`, the first of `sourcing.wants` the
    shop holds that is held for no open promise (`held_for`); else None."""
    if pays is not None:
        return pays if pays in sourcing.wants and state.held(pays) > 0 else None
    return next((r for r in sourcing.wants if state.held(r) > 0 and not held_for(state, world, r)), None)


def source(state: State, world: World, command: Source) -> State:
    sourcing = next((s for s in world.content.sourcing if s.id == command.sourcing), None)
    if sourcing is None:
        raise Refused("unknown_sourcing")
    if sourcing.supply.kind != "forage" and state.slot is not SOURCING_SLOT:
        raise Refused("wrong_slot")
    if not _comes(state, world, sourcing):
        raise Refused("not_today")
    if (sourcing.id, state.day) in state.bought or tended(world, sourcing, state.bought, state.day):
        raise Refused("already_bought")
    after = spend(state, world, sourcing.hours)
    if command.pays is not None and command.pays not in sourcing.wants:
        raise Refused("not_wanted")
    paid = price(state, world, sourcing, command.pays)
    if sourcing.wants and paid is None:
        held = command.pays is None and any(state.held(r) > 0 for r in sourcing.wants)
        raise Refused("held_for_promise" if held else "not_in_stock")
    if paid is not None:
        after = take(after, ((paid, 1),))
    if is_lot(world, sourcing) or sourcing.supply.kind == "herb_bed":
        after = replace(after, bought=(*after.bought, (sourcing.id, state.day)))
    if sourcing.arrives_in_days == 0:
        return put(after, brought(state, world, sourcing))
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
    """Every sourcing whose supply comes now, in content order. Kept per state (`passing/kept.py`): the slot's own
    passing, the cart's squeezes and each of a player's choices ask it of the same one."""
    kept = _offers_kept.of(state, world)
    if None not in kept:
        kept[None] = _offers(state, world)
    return kept[None]


_offers_kept = Kept[None, tuple[Offer, ...]]()


def _offers(state: State, world: World) -> tuple[Offer, ...]:
    if frozen(state):
        return ()
    return tuple(Offer(s, price(state, world, s), _refusal(state, world, s), brought(state, world, s))
                 for s in world.content.sourcing if _comes(state, world, s))


def sourceable(state: State, world: World) -> tuple[Sourcing, ...]:
    """The sourcings `Source` would accept now, in content order."""
    return tuple(o.sourcing for o in offers(state, world) if o.refused is None)


def feeds_owed(state: State, world: World, sourcing: Sourcing) -> bool:
    """Some piece of owed work (`needs.py`, `owed_inputs`: an owed remedy's recipe, an owed forgetting's bundle) is short
    of inputs, and what `sourcing` brings now holds every one of them."""
    brings = frozenset(x for x, n in brought(state, world, sourcing) if n > 0)
    shorts = ({x for x, n in inputs if state.held(x) < n} for inputs in owed_inputs(state, world))
    return any(short and short <= brings for short in shorts)


def stops(state: State, world: World) -> bool:
    today = next((d for d in world.content.days.played if d.day == state.day), None)
    if not state.ledger:
        return today is not None and today.event_hold and any(s.supply.kind == "event" for s in sourceable(state, world))
    return any(today is not None or s.supply.kind == "event" or (s.supply.kind == "herb_bed" and feeds_owed(state, world, s))
               for s in sourceable(state, world))
