"""Setting a remedy aside for a promise, and the villager calling back for it (docs/decisions/counter.md, "A promised
remedy is set aside, and collected"). The only ways a remedy reaches an owed commission are making it for that
commission (`Make(recipe, aside)`, `make.py`) and setting one aside from the shelf, so who a scarce jar is for is always
the player's choice.

- `SetAside(visit)`: free, in any slot. Takes one of the remedy the commission for `visit` owes from stock and marks the
  commission `set_aside`. Refused, in this order: `not_owed` (no commission for `visit` owes a counter remedy),
  `already_set_aside`, `not_in_stock`.

A commission with a remedy set aside never lapses (`visits.py`, `expire`). Its villager's return scene (`Visit.returns`)
comes first on entering the next front-room slot the shopkeeper is awake for (`slots.py`, `enter`), and when it goes it
hands the remedy over (`visits.py`, `taken`), as any other visit or scene of theirs going does first. `calls_back` is
when that is, the one answer the wall note shows and a wait is held to (`wait.py`)."""

from dataclasses import replace

from ..commands import SetAside
from ..day import ORDER, Slot
from ..errors import Refused
from ..state import Open, State
from ..stock import take
from ..world import World
from .visits import owed


def asidable(state: State, visit: str, remedy: str | None = None) -> Open:
    """The commission for `visit` a remedy can be set aside for (one of `remedy`, when given). Refused `not_owed` when no
    commission for `visit` owes a counter remedy (or owes another), `already_set_aside` when one is set aside for it."""
    entry = owed(state, visit)
    if entry is None or entry.owes is None or (remedy is not None and entry.owes != remedy):
        raise Refused("not_owed")
    if entry.set_aside:
        raise Refused("already_set_aside")
    return entry


def aside(state: State, entry: Open) -> State:
    """`state` with one of `entry.owes` taken from stock and set aside for it; Refused `not_in_stock` when none is held."""
    after = take(state, (((entry.owes or ""), 1),))
    return replace(after, ledger=tuple(replace(o, set_aside=True) if o.visit == entry.visit else o for o in state.ledger))


def set_aside(state: State, world: World, command: SetAside) -> State:
    return aside(state, asidable(state, command.visit))


def calls_back(state: State, world: World, visit: str) -> tuple[int, Slot]:
    """The day and slot the villager calls back in for the remedy set aside for `visit`: this slot while their return
    scene is still to come in it, else the next front-room slot that the shopkeeper is not asleep in."""
    if world.content.visit_by_id[visit].returns in state.next_up:
        return state.day, state.slot
    return next_front_room(state, state.day, state.slot)


def next_front_room(state: State, day: int, slot: Slot) -> tuple[int, Slot]:
    """The first front-room slot after `slot` on `day` that the shopkeeper is not asleep in: where a remedy set aside in
    `slot` is called back for."""
    i = ORDER.index(slot)
    while True:
        i += 1
        if i == len(ORDER):
            day, i = day + 1, 0
        if ORDER[i] is not Slot.NIGHT and not state.asleep(day, ORDER[i]):
            return day, ORDER[i]
