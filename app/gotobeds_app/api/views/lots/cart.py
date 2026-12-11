"""What the cart's lots make the shop say (docs/decisions/trade.md, "The cart's lots turn in a fixed order"): the line for a
lot bought, and the line for a cart afternoon ended with a lot unbought; which lots were bought is read off the log since no state holds it."""

from .... import engine
from ....saves.interface import Stored
from ...line_views import LineView, line_view


def _lot(world: engine.World, sourcing: str) -> engine.Sourcing | None:
    lots = world.content.lots
    found = next((s for s in world.content.sourcing if s.id == sourcing), None)
    return found if lots is not None and found is not None and found.supply.kind == "event" and found.supply.ref == lots.event else None


def bought_line(before: engine.State, after: engine.State, command: engine.Command, world: engine.World) -> list[LineView]:
    """The lot's bought line, naming what was paid and what came, when `command` bought a lot; else nothing."""
    lots = world.content.lots
    lot = _lot(world, command.sourcing) if isinstance(command, engine.Source) else None
    if lots is None or lot is None or not isinstance(command, engine.Source):
        return []
    paid = command.pays or next(o.takes for o in engine.offers(before, world) if o.sourcing.id == lot.id)
    name = next(i.name for i in world.content.ingredients if i.id == lot.brings[0][0])
    good = name[0].lower() + name[1:]
    return [line_view(world.content, lots.bought, after, {"pays": lots.said[paid or ""], "good": good})]


def lots_on_offer(state: engine.State, world: engine.World) -> frozenset[str]:
    """The cart's lots on offer now."""
    return frozenset(o.sourcing.id for o in engine.offers(state, world) if _lot(world, o.sourcing.id) is not None)


def cart_open(state: engine.State, world: engine.World) -> bool:
    """The cart's lots are on offer now, so ending the slot lets them go."""
    return bool(lots_on_offer(state, world))


def bought_lots(stored: Stored, state: engine.State, world: engine.World) -> frozenset[str]:
    """The lots bought on `state`'s day: the whole log replayed, since the day's purchases are in no saved state."""
    at = engine.new_game(stored.seed, world)
    bought: set[str] = set()
    for command in (engine.from_wire(c.kind, dict(c.payload)) for c in stored.tail):
        after = engine.apply(at, command, world)
        if at.day == state.day and isinstance(command, engine.Source) and _lot(world, command.sourcing) is not None:
            bought.add(command.sourcing)
        at = after
    return frozenset(bought)


def unbought_line(state: engine.State, world: engine.World, bought: frozenset[str]) -> LineView | None:
    """The line saying the cart goes on without the shop's order, when a lot on offer is still unbought."""
    lots = world.content.lots
    return None if lots is None or not lots_on_offer(state, world) - bought else line_view(world.content, lots.unbought, state)
