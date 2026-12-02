"""The wait the settled counter offers (docs/decisions.md, "A slot with nothing more in it closes on a vignette"): work is
open but blocked on an arrival, so waiting for that arrival is a real choice. It is one of the calendar's own waits
(`end_slot.waitable`), so what it shows is what `WaitFor` does.

`blocked_wait(state, world)`: None while someone is at the counter, with nothing on the ledger, or once an ending is
fixed. Otherwise the event the rules let the player wait for now (`preview_wait` accepts it) that arrives first, among
those whose goods unblock a recipe: one not makeable now, known by the arrival's day, whose every input the shop holds
too few of comes with the event, and whose remedy is owed on the ledger or of whose inputs the shop holds some already
(Wilf's eel, and the salt the carter brings). None when no arrival unblocks anything."""

from ..counter.order import counter
from ..end_slot import Waitable, waitable
from ..endings.after import frozen
from ..make import makeable
from ..state import State
from ..world import World
from .schedule import arrivals_on


def _unblocks(state: State, world: World, brings: frozenset[str], day: int) -> bool:
    ready = {r.id for r in makeable(state, world)}
    for recipe in world.content.recipes:
        if recipe.id in ready or recipe.known_day > day:
            continue
        short = {x for x, n in recipe.inputs if state.held(x) < n}
        owed = any(o.owes == recipe.makes for o in state.ledger)
        if short and short <= brings and (owed or any(state.held(x) for x, _ in recipe.inputs)):
            return True
    return False


def blocked_wait(state: State, world: World) -> Waitable | None:
    if not state.ledger or frozen(state) or counter(state, world) is not None:
        return None
    offered = sorted((w.preview.arrives.day, k, w) for k, w in enumerate(waitable(state, world))
                     if w.kind == "event" and w.preview is not None)
    for day, _, w in offered:
        brings = frozenset(x for a in arrivals_on(world, day) if a.by == "event" and a.ref == w.id for x in a.ingredients)
        if brings and _unblocks(state, world, brings, day):
            return w
    return None
