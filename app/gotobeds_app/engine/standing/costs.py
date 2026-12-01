"""What the workings cost the shopkeeper (docs/systems.md, "Costs"; docs/decisions.md, "What the workings cost, and why
each cost bites").

Years: the k-th keeping or calling back costs k + `PRICE_OVER_COUNT` years (3, 4, 5...), and a renewal counts as one.
`State.keepings` lists the k paid so far, each by its day; the years spent are derived from it, never stored beside it. At `YEARS_LIMIT` years spent
the shopkeeper walks into the marsh, and `apply` refuses every later command with `walked_into_marsh`; the ending that
follows is not built yet.

Sleep: each releasing costs the next morning (`back_room/release.py`); `State.slept` lists those mornings and
`mornings_slept` counts them, the measure an ending reads. Memories arrive with the working that costs them."""

from dataclasses import replace

from ..state import State

PRICE_OVER_COUNT = 2
"""The k-th keeping costs k + this many years."""
YEARS_LIMIT = 45
"""Years spent at which the shopkeeper walks into the marsh."""


def keeping_price(state: State) -> int:
    """The years the next keeping or calling back costs."""
    return len(state.keepings) + 1 + PRICE_OVER_COUNT


def years_spent(state: State) -> int:
    """Years paid so far: the sum of k + `PRICE_OVER_COUNT` over the keepings paid."""
    k = len(state.keepings)
    return k * (k + 1) // 2 + PRICE_OVER_COUNT * k


def mornings_slept(state: State) -> int:
    """Mornings slept through, paid for releasings."""
    return len(state.slept)


def walked_into_marsh(state: State) -> bool:
    return years_spent(state) >= YEARS_LIMIT


def pay_keeping(state: State) -> State:
    """`state` with one more keeping paid for today, at `keeping_price(state)`."""
    return replace(state, keepings=(*state.keepings, state.day))
