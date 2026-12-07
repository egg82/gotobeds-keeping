"""What the workings cost the shopkeeper (docs/systems.md, "Costs"; docs/decisions/workings.md, "What the workings cost,
and why each cost bites").

Years: the k-th keeping or calling back costs k + `PRICE_OVER_COUNT` years (3, 4, 5...), and a renewal counts as one.
`keepings_paid` is k so far, counted off `State.workings`; the years spent are derived from it, never stored beside it.
The working that brings the years spent to `YEARS_LIMIT` is done that night, and the shopkeeper walks into the marsh at
the next dawn (`walk_day`), the ending fixed then (`endings/pick.py`). Its preview says so first: `takes_last_years`.
Every other one's preview says the years it leaves, `years_after_next`, and, once few are left, how many more fit
before the last years (`room_shown` of `room_after_next`).

Sleep: each releasing costs the next morning (`back_room/release.py`); `State.slept` lists those mornings and
`mornings_slept` counts them, the measure an ending reads. A stay-up (`back_room/stay_up.py`) is paid the same way.

Sleep also shows standing: `sleep_band` is how many of `SLEEP_BANDS` the mornings slept have reached, and the page draws
the shop later at every hour by it (placeholders, tuned with the other costs).

Memories: a forgetting spends one for each herb it burns (`back_room/forgetting.py`), each by rule, never by choice:
the recipe made most often so far, ties to the one made most recently (`memory_at_stake`), then the same rule over what
is left (`memories_at_stake`, which a forgetting's preview names). `forget` puts them on `State.forgotten`, blank jar
labels, resets their mastery counts and records the forgetting on `State.workings` once, however many it spent; making
one again relearns it at its first-make hours (`make.py`). `memories_spent` counts the blank labels."""

from dataclasses import replace

from ..state import State

SLEEP_BANDS = (1, 3, 6)
"""Mornings slept at which the shop looks one step later."""
YEARS_BANDS = (("none", 0), ("first", 3), ("second", 7), ("third", 12), ("plain", 18))
"""(band, the fewest years spent it needs), lowest first: each of "first", "second", "third" and "plain" is the running
total after that keeping; the street's lines key on them (`years_line.py`)."""
PRICE_OVER_COUNT = 2
"""The k-th keeping costs k + this many years."""
YEARS_LIMIT = 45
"""Years spent at which the shopkeeper walks into the marsh."""
ROOM_SHOWN = 2
"""A working's price says how many more fit before the last years only when it is this many or fewer, so the cost
never reads as a meter to spend down from the first working."""
PAID_IN_YEARS = ("keeping", "calling_back")
"""The kinds of working on `State.workings` that cost years."""
WORKING_KINDS = (*PAID_IN_YEARS, "forgetting", "releasing")
"""Every kind of working `State.workings` records."""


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


def years_band(state: State) -> str:
    """The band the years spent have reached, `"none"` before the first working that costs years."""
    spent = years_spent(state)
    return [band for band, fewest in YEARS_BANDS if spent >= fewest][-1]


def years_crossed(before: State, after: State) -> str | None:
    """The band a payment of years took the shopkeeper into, from the state `before` it to the one `after`: the highest one
    when it crossed two, None when it crossed none. The years only grow, so each band is entered once a save."""
    entered = years_band(after)
    return entered if entered != years_band(before) else None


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


def _blank(state: State, recipe: str) -> State:
    return replace(state, forgotten=(*state.forgotten, recipe), made=tuple((r, n) for r, n in state.made if r != recipe),
                   last_made=tuple(r for r in state.last_made if r != recipe))


def memories_at_stake(state: State, n: int) -> tuple[str, ...]:
    """The recipes `n` memories would take, in the order spent: `memory_at_stake`, then again with that one blanked.
    Shorter than `n` when fewer recipes have been made."""
    out: list[str] = []
    while len(out) < n and (recipe := memory_at_stake(state)) is not None:
        out.append(recipe)
        state = _blank(state, recipe)
    return tuple(out)


def too_few_memories(state: State, n: int) -> bool:
    """Spending `n` memories would need more recipes than have been made."""
    return len(memories_at_stake(state, n)) < n


def forget(state: State, n: int = 1) -> State:
    """`state` with `memories_at_stake(state, n)` spent: each blanked and its mastery count reset, and one forgetting
    recorded on `State.workings`. Unchanged when nothing has been made."""
    spent = memories_at_stake(state, n)
    for recipe in spent:
        state = _blank(state, recipe)
    return replace(state, workings=(*state.workings, (state.day, "forgetting"))) if spent else state


def blank_all(state: State, recipes: tuple[str, ...]) -> State:
    """`state` with every one of `recipes` not blank already blanked as `forget` blanks one, and no working recorded."""
    for recipe in recipes:
        state = state if recipe in state.forgotten else _blank(state, recipe)
    return state


def walk_day(state: State) -> int | None:
    """The dawn the shopkeeper walks into the marsh: the day after the night of the working that brought the years spent
    to `YEARS_LIMIT`; None before."""
    years, k = 0, 0
    for day, kind in state.workings:
        if kind in PAID_IN_YEARS:
            k += 1
            years += k + PRICE_OVER_COUNT
            if years >= YEARS_LIMIT:
                return day + 1
    return None


def takes_last_years(state: State) -> bool:
    """The next keeping, renewal or calling back brings the years spent to `YEARS_LIMIT`: at dawn the shopkeeper walks
    into the marsh."""
    return years_spent(state) < YEARS_LIMIT <= years_spent(state) + keeping_price(state)


def years_after_next(state: State) -> int:
    """The years spent once the next keeping, renewal or calling back is paid."""
    return years_spent(pay_keeping(state))


def room_after_next(state: State) -> int | None:
    """How many more keepings, renewals or callings back, at the prices that follow, still leave the years spent under
    `YEARS_LIMIT` once the next one is paid: the one after those takes the last years. None when the next one does."""
    state = pay_keeping(state)
    if years_spent(state) >= YEARS_LIMIT:
        return None
    room = 0
    while not takes_last_years(state):
        state, room = pay_keeping(state), room + 1
    return room


def room_shown(state: State) -> int | None:
    """`room_after_next` when it is `ROOM_SHOWN` or fewer, what the next working's price says; None otherwise."""
    room = room_after_next(state)
    return room if room is not None and room <= ROOM_SHOWN else None


YEARS_LEFT = ("edge", "room")
"""Where a `when` on `years` `"left"` stands: `"edge"` when the next working's price would name the walk or the room left
(`at_edge`), `"room"` otherwise."""


def at_edge(state: State) -> bool:
    """The years left are at the edge: the next keeping's price takes the last years, or says how many more fit
    (`room_shown`, the workings-to-spare figure). The marsh is past it."""
    return years_spent(state) < YEARS_LIMIT and (takes_last_years(state) or room_shown(state) is not None)


def pay_calling_back(state: State) -> State:
    """`state` with one calling back paid for today, at `keeping_price(state)`."""
    return replace(state, workings=(*state.workings, (state.day, "calling_back")))


def pay_keeping(state: State) -> State:
    """`state` with one more keeping paid for today, at `keeping_price(state)`."""
    return replace(state, workings=(*state.workings, (state.day, "keeping")))
