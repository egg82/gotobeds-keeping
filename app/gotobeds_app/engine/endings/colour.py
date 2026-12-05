"""How the ending reached is coloured (story bible, Story tab, "How the cost colours it" and "The shop"). The numbers are
tuning placeholders, read out by the simulator, not yet playtested.

Every ending but The shop is coloured by the cost the shopkeeper paid most often: years (each keeping or calling back
paid, renewals included), sleep (each morning slept through) or memories (each forgetting). Spending very little in
all, at most `LIGHT_MOST` payments, gives the light version instead, the hardest to reach. Ties go to the cost listed
first in `COSTS`.

The shop is coloured by the front counter instead: the more promises kept there, the more customers come in on the last
morning. A promise kept at the counter is a diagnosis or ask visit concluded there with one of its outcomes (a remedy
served or handed over, a pick taken), never one let go, lapsed or concluded at night."""

from ..standing.costs import keepings_paid, mornings_slept
from ..state import State
from ..world import World

COSTS = ("years", "sleep", "memories")
LIGHT = "light"
COST_COLOURS = (*COSTS, LIGHT)
"""Every colouring of an ending coloured by cost."""
LIGHT_MOST = 4
"""Payments of any cost, in all, at or under which the ending is the light version."""
SHOP_COLOURS = ("few", "some", "many")
"""How many customers come in on The shop's last morning, by promises kept at the counter."""
SHOP_BANDS = (5, 10)
"""Promises kept at the counter at which The shop moves up a colouring."""


def payments(state: State) -> dict[str, int]:
    """How many times the shopkeeper paid each of `COSTS`."""
    forgettings = sum(kind == "forgetting" for _, kind in state.workings)
    return {"years": keepings_paid(state), "sleep": mornings_slept(state), "memories": forgettings}


def by_cost(state: State) -> str:
    """The cost paid most often, or `LIGHT` when little was paid in all."""
    paid = payments(state)
    if sum(paid.values()) <= LIGHT_MOST:
        return LIGHT
    return max(COSTS, key=lambda c: paid[c])


def heavier(state: State, pair: tuple[str, str]) -> str:
    """Which of two `COSTS` was paid more often; a tie goes to the first named, as colouring ties do."""
    first, second = pair
    paid = payments(state)
    return first if paid[first] >= paid[second] else second


def promises_kept(state: State, world: World) -> int:
    """Diagnosis and ask visits concluded at the counter with one of their outcomes. An ordinary customer served on the
    spot was never promised anything, so none counts (docs/decisions/counter.md, "The front room's ordinary
    customers")."""
    walk_ins = world.content.customers.visits if world.content.customers is not None else frozenset[str]()
    visits = {v.id: v for v in world.content.visits if v.kind != "trade" and v.id not in walk_ins}
    kept = 0
    for beat, result in state.results:
        reply = visits[beat].on_outcome.get(result) if beat in visits else None
        kept += reply is not None and not reply.at_night
    return kept


def by_counter(state: State, world: World) -> str:
    """The shop's colouring: `SHOP_COLOURS`, one step up at each of `SHOP_BANDS` promises kept."""
    kept = promises_kept(state, world)
    return SHOP_COLOURS[sum(kept >= n for n in SHOP_BANDS)]


RELEASED_COLOURS = ("sleep", LIGHT)
"""Everyone else is all right's colourings: no keeping, calling back or forgetting is ever worked in it, so sleep is the
only cost it can pay (story bible, Story tab, "Everyone else is all right": two versions, sleep and light)."""


def colours_of(kind: str) -> tuple[str, ...]:
    """Every colouring an ending of `kind` can have. The marsh is never light: the years alone that it takes are more
    payments than `LIGHT_MOST`."""
    if kind == "everyone_else":
        return RELEASED_COLOURS
    return SHOP_COLOURS if kind == "shop" else COSTS if kind == "marsh" else COST_COLOURS
