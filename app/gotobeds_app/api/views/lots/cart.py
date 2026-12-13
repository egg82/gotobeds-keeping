"""What the cart's lots make the shop say (docs/decisions/trade.md, "The cart's lots turn in a fixed order"): the line for a
lot bought, and the line for a cart afternoon ended with a lot unbought."""

from .... import engine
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


def unbought_line(state: engine.State, world: engine.World) -> LineView | None:
    """The line saying the cart goes on with the goods still unbought, when a lot on offer is unbought: every one named,
    in the order the cart offers them."""
    lots = world.content.lots
    unbought = [o.sourcing for o in engine.offers(state, world) if _lot(world, o.sourcing.id) is not None and (o.sourcing.id, state.day) not in state.bought]
    if lots is None or not unbought:
        return None
    names = {i.id: i.name for i in world.content.ingredients}
    goods = [names[s.brings[0][0]].lower() for s in unbought]
    said = f"{', '.join(goods[:-1])} and {goods[-1]}" if len(goods) > 1 else goods[0]
    return line_view(world.content, lots.unbought_some, state, {"good": said})
