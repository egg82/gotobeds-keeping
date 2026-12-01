"""What the workings cost the shopkeeper (docs/systems.md, "Costs"; docs/decisions.md, "What the workings cost, and why
each cost bites").

Years: the k-th keeping or calling back costs k + `PRICE_OVER_COUNT` years (3, 4, 5...), and a renewal counts as one.
`keepings_paid` is k so far, counted off `State.workings`; the years spent are derived from it, never stored beside it.
At `YEARS_LIMIT` years spent the shopkeeper walks into the marsh, and `apply` refuses every later command with `walked_into_marsh`; the ending that
follows is not built yet.

Sleep: each releasing costs the next morning (`back_room/release.py`); `State.slept` lists those mornings and
`mornings_slept` counts them, the measure an ending reads. A stay-up (`back_room/stay_up.py`) is paid the same way.

Sleep also shows standing: `sleep_band` is how many of `SLEEP_BANDS` the mornings slept have reached, and the page draws
the shop later at every hour by it (placeholders, tuned with the other costs).

Memories: a forgetting spends one by rule, never by choice: the recipe made most often so far, ties to the one made most
recently (`memory_at_stake`, which a forgetting's preview names). `forget` puts it on `State.forgotten`, a blank jar
label, resets its mastery count and records the forgetting on `State.workings`; making it again relearns it at its first-make hours (`make.py`). `memories_spent`
counts the blank labels. No content calls `forget` yet."""

from dataclasses import replace

from ..state import State

SLEEP_BANDS = (1, 3, 6)
"""Mornings slept at which the shop looks one step later."""
PRICE_OVER_COUNT = 2
"""The k-th keeping costs k + this many years."""
YEARS_LIMIT = 45
"""Years spent at which the shopkeeper walks into the marsh."""
PAID_IN_YEARS = ("keeping", "calling_back")
"""The kinds of working on `State.workings` that cost years."""


def keepings_paid(state: State) -> int:
    """Keepings and callings back paid for, renewals included."""
    return sum(kind in PAID_IN_YEARS for _, kind in state.workings)


def keeping_price(state: State) -> int:
    """The years the next keeping or calling back costs."""
    return keepings_paid(state) + 1 + PRICE_OVER_COUNT


def years_spent(state: State) -> int:
    """Years paid so far: the sum of k + `PRICE_OVER_COUNT` over the keepings paid."""
    k = keepings_paid(state)
    return k * (k + 1) // 2 + PRICE_OVER_COUNT * k


def mornings_slept(state: State) -> int:
    """Mornings slept through, paid for releasings."""
    return len(state.slept)


def sleep_band(state: State) -> int:
    """How many of `SLEEP_BANDS` the mornings slept have reached: 0 for a well-rested shopkeeper."""
    return sum(mornings_slept(state) >= n for n in SLEEP_BANDS)


def memories_spent(state: State) -> int:
    """Memories spent: each blanks one jar label."""
    return len(state.forgotten)


def memory_at_stake(state: State) -> str | None:
    """The recipe a forgetting would take: the one made most often, ties to the most recently made; None when nothing
    has been made."""
    counts = dict(state.made)
    order = {r: i for i, r in enumerate(state.last_made)}
    made = [r for r, n in counts.items() if n > 0]
    return max(made, key=lambda r: (counts[r], order.get(r, -1)), default=None)


def forget(state: State) -> State:
    """`state` with `memory_at_stake` spent: blanked, and its mastery count reset. Unchanged when nothing has been made."""
    recipe = memory_at_stake(state)
    if recipe is None:
        return state
    return replace(state, forgotten=(*state.forgotten, recipe), made=tuple((r, n) for r, n in state.made if r != recipe),
                   last_made=tuple(r for r in state.last_made if r != recipe),
                   workings=(*state.workings, (state.day, "forgetting")))


def walked_into_marsh(state: State) -> bool:
    return years_spent(state) >= YEARS_LIMIT


def pay_calling_back(state: State) -> State:
    """`state` with one calling back paid for today, at `keeping_price(state)`."""
    return replace(state, workings=(*state.workings, (state.day, "calling_back")))


def pay_keeping(state: State) -> State:
    """`state` with one more keeping paid for today, at `keeping_price(state)`."""
    return replace(state, workings=(*state.workings, (state.day, "keeping")))
