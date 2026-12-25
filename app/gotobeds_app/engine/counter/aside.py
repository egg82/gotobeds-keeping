"""Setting a remedy aside for a promise, and the villager calling back for it (docs/decisions/counter.md, "A promised
remedy is set aside, and collected"). The only ways a remedy reaches an owed commission are making it for that
commission (`Make(recipe, aside)`, `make.py`) and setting one aside from the shelf, so who a scarce jar is for is always
the player's choice.

- `SetAside(visit)`: free, in any slot. Takes one of the remedy the commission for `visit` owes from stock and marks the
  commission `set_aside`. Refused, in this order: `not_owed` (no commission for `visit` owes a counter remedy),
  `already_set_aside`, `not_in_stock`.
- `MoveAside(visit, source)`: free, in any slot. Re-points the unit set aside for the commission for `source` to the
  one for `visit`, which owes the same remedy and holds none: the promise left without one is owed again, with no lapse
  and no echo. Refused, in this order: `not_owed` (either names no commission owing a counter remedy),
  `not_same_remedy`, `already_set_aside` (`visit` holds one), `nothing_set_aside` (`source` holds none). A call-back
  already due this slot passes to the new holder's villager.

A commission with a remedy set aside never lapses (`visits.py`, `expire`). Its villager's return scene (`Visit.returns`)
comes first on entering the next front-room slot the shopkeeper is awake for (`slots.py`, `enter`), and when it goes it
hands the remedy over (`visits.py`, `taken`), as any other visit or scene of theirs going does first. `calls_back` is
when that is, the one answer the wall note shows and a wait is held to (`wait.py`)."""

from ..commands import MoveAside, SetAside
from ..day import ORDER, Slot
from ..errors import Refused
from ..state import Open, State, replace
from ..stock import take
from ..world import World
from .order import counter
from .visits import owed, takes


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


def movable(state: State, command: MoveAside) -> tuple[Open, Open]:
    """The commissions (`command.visit`'s, `command.source`'s) a move is between, or the refusal for it."""
    target, source = owed(state, command.visit), owed(state, command.source)
    if target is None or source is None:
        raise Refused("not_owed")
    if source.owes != target.owes:
        raise Refused("not_same_remedy")
    if target.set_aside:
        raise Refused("already_set_aside")
    if not source.set_aside:
        raise Refused("nothing_set_aside")
    return target, source


def move_aside(state: State, world: World, command: MoveAside) -> State:
    """`state` with the unit set aside for `command.source` set aside for `command.visit` instead."""
    target, source = movable(state, command)
    visits = world.content.visit_by_id
    old, new = visits[source.visit].returns, visits[target.visit].returns
    next_up = tuple(new if r == old else r for r in state.next_up)
    ledger = tuple(replace(o, set_aside=o.visit == target.visit) if o.visit in (target.visit, source.visit) else o for o in state.ledger)
    return replace(state, ledger=ledger, next_up=tuple(r for r in next_up if r is not None))


def move_source(state: State, visit: str) -> str | None:
    """The commission a unit could be moved to `visit` from: the first other open promise, in ledger order, that a
    `MoveAside` would be accepted from; None when there is none."""
    for other in state.ledger:
        try:
            movable(state, MoveAside(visit, other.visit))
        except Refused:
            continue
        return other.visit
    return None


def calls_back(state: State, world: World, visit: str) -> tuple[int, Slot]:
    """The day and slot the villager calls back in for the remedy set aside for `visit`: this slot while their return
    scene is still to come in it, or while a scene of theirs is at the counter by day (it takes the remedy as it goes,
    `taken`), else the next front-room slot that the shopkeeper is not asleep in. A visit of theirs at the counter is not
    counted: answering it hands nothing set aside over."""
    here = counter(state, world)
    takes_now = (state.slot is not Slot.NIGHT and here is not None and here in world.content.scene_by_id
                 and takes(world, here, visit))
    if world.content.visit_by_id[visit].returns in state.next_up or takes_now:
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
