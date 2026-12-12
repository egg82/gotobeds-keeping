"""What Bryony's routes make the shop say (docs/decisions/trade.md, "Bryony walks the route you pick"): the slip's prompt while
a route can be picked, and the line for a route picked, the wary morning's when she takes it from a note."""

from .... import engine
from ...line_views import LineView, line_view


def route_prompt(state: engine.State, world: engine.World) -> LineView | None:
    """The slip's prompt while a route can be picked; None otherwise, once one has been walked included."""
    picking = world.content.picking
    if picking is None or not any(engine.is_route(world, o.sourcing) and o.refused is None for o in engine.offers(state, world)):
        return None
    return line_view(world.content, picking.prompt_wary if engine.holds(state, world, picking.wary) else picking.prompt, state)


def walked_line(before: engine.State, after: engine.State, command: engine.Command, world: engine.World) -> list[LineView]:
    """The line for the route `command` picked; nothing for any other command."""
    picking = world.content.picking
    if picking is None or not isinstance(command, engine.Source):
        return []
    route = next((s for s in world.content.sourcing if s.id == command.sourcing and engine.is_route(world, s)), None)
    if route is None:
        return []
    return [line_view(world.content, picking.walked_wary if engine.holds(before, world, picking.wary) else picking.walked, after)]
