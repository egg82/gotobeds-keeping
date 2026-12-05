"""The wait the settled counter offers (docs/decisions/days.md, "A slot with nothing more in it closes on a vignette,
and the odd one is off"): something on the ledger is blocked on an arrival, so waiting for that arrival is a real
choice. It is one of the calendar's own waits (`end_slot.waitable`), so what it shows is what `WaitFor` does.

`blocked_wait(state, world)`: None while someone is at the counter or once an ending is fixed. Otherwise the event the
rules let the player wait for now (`preview_wait` accepts it) that arrives first, among those whose goods unblock a
recipe something on the ledger needs: one not makeable now, known by the arrival's day, whose every input the shop holds
too few of comes with the event, and whose remedy is owed (an owed commission or hand-over, or a trade coming:
`passing/empty.py`, `owed_remedies`) or which a want names (Wilf's eels, and the salt the carter brings:
`counter/wants.py`). Stock alone never offers a wait. None when no arrival unblocks anything."""

from ..content import Recipe
from ..counter.order import counter
from ..counter.wants import standing
from ..end_slot import Waitable, waitable
from ..endings.after import frozen
from ..make import makeable
from ..passing.empty import owed_remedies
from ..state import State
from ..world import World
from .schedule import arrivals_on


def _unblocks(state: State, world: World, needed: list[Recipe], brings: frozenset[str], day: int) -> bool:
    ready = {r.id for r in makeable(state, world)}
    for recipe in needed:
        short = {x for x, n in recipe.inputs if state.held(x) < n}
        if recipe.id not in ready and recipe.known_day <= day and short and short <= brings:
            return True
    return False


def blocked_wait(state: State, world: World) -> Waitable | None:
    if frozen(state) or counter(state, world) is not None:
        return None
    owed, wanted = owed_remedies(state, world), {w.recipe for _, w in standing(state, world)}
    needed = [r for r in world.content.recipes if r.makes in owed or r.id in wanted]
    if not needed:
        return None
    offered = sorted((w.preview.arrives.day, k, w) for k, w in enumerate(waitable(state, world))
                     if w.kind == "event" and w.preview is not None)
    for day, _, w in offered:
        brings = frozenset(x for a in arrivals_on(world, day) if a.by == "event" and a.ref == w.id for x in a.ingredients)
        if brings and _unblocks(state, world, needed, brings, day):
            return w
    return None
