"""Calling back in the back room (docs/decisions.md, "What the workings cost, and why each cost bites" and "A calling back
is a sealed bottle"): a commission owed a calling back (`Open.calls`) is done at night by sealing a witch bottle, which
takes the whole night and costs the next keeping's price in years.

`CallBack(visit, layers)`: refusals, in order: `no_calling` (no commission for `visit` is owed a calling back), then as
`Thread` is refused before the bottle is read (`not_night`, `slot_closed`, `not_enough_hours`), then the case's own codes
(`world.World`'s `Calling.seal`; `uncalled` when the bottle calls the wrong thing, so the player tries again for
nothing), then `not_in_stock` when an ingredient the layers use up (the sundew) is not held. When it calls: the night's
hours are spent; one calling back is paid for at `keeping_price` (`standing/costs.py`), recorded `"calling_back"` on
`State.workings`, so it sticks the water mark like a keeping (`marsh/hold.py`); the layers' ingredients leave stock;
the case's ring hangs on the wall with no due date, held by the ring's content `holders`, recording the case and the
night (`Hung.called`): the water holds it, so it never falls due, but it counts toward the spread and can be released
(design ruling on #99); the commission leaves the ledger recording the case's `outcome` id as the visit's result, and
the visit concludes as a threading's does (`counter/visits.py`, `concluded`), its term paid (`counter/terms.py`).

`call_work(state, world)` lists every commission owed a calling back, in ledger order, with what sealing it costs and
why `CallBack` would be refused before the bottle is read. It is the listing the page offers and the bottle's seal
preview: `years` is `keeping_price`, the same function `CallBack` pays by."""

from dataclasses import dataclass, replace

from ..commands import CallBack
from ..counter import terms
from ..counter.visits import concluded, visit_of
from ..errors import Refused
from ..standing.costs import keeping_price, pay_calling_back
from ..state import Hung, Open, State
from ..stock import take
from ..world import World
from .night import NIGHT_WORK_HOURS, spend_night
from .wall import hung, ring_of
from ..endings.after import frozen


@dataclass(frozen=True)
class CallWork:
    visit: str
    calling: str
    """The calling case to play."""
    ring: str
    """The ring a calling back hangs on the wall."""
    due: int
    hours: int
    years: int
    """What sealing it costs: the next keeping's price."""
    refused: str | None
    """Why `CallBack` would be refused before the bottle is read, or None."""


def _owed(state: State, visit: str) -> Open | None:
    return next((o for o in state.ledger if o.visit == visit and o.calls is not None), None)


def _start(state: State, world: World, visit: str) -> tuple[Open, State]:
    entry = _owed(state, visit)
    if entry is None:
        raise Refused("no_calling")
    return entry, spend_night(state, world)


def _refusal(state: State, world: World, visit: str) -> str | None:
    try:
        _start(state, world, visit)
    except Refused as refused:
        return refused.reason
    return None


def call_work(state: State, world: World) -> tuple[CallWork, ...]:
    if frozen(state):
        return ()
    return tuple(CallWork(o.visit, o.calls, world.callings[o.calls].ring, o.due, NIGHT_WORK_HOURS, keeping_price(state),
                          _refusal(state, world, o.visit))
                 for o in state.ledger if o.calls is not None)


def _hang(state: State, world: World, ring_id: str, calling: str) -> State:
    called = Hung(ring_id, None, ring_of(world, ring_id).holders, called=(calling, state.day))
    current = hung(state, ring_id)
    if current is None:
        return replace(state, wall=(*state.wall, called))
    return replace(state, wall=tuple(called if h is current else h for h in state.wall))


def call_back(state: State, world: World, command: CallBack) -> State:
    entry, after = _start(state, world, command.visit)
    calling = entry.calls or ""
    case = world.callings[calling]
    done = case.seal(command.layers)
    after = take(after, tuple((i, 1) for i in done.uses))
    after = _hang(pay_calling_back(after), world, case.ring, calling)
    visit = visit_of(world, entry.visit)
    if visit is not None and entry.outcome is not None:
        after = concluded(after, world, visit, visit.on_outcome[entry.outcome])
    after = terms.pay(after, world, entry)
    return replace(after, ledger=tuple(o for o in after.ledger if o is not entry),
                   results=(*after.results, (entry.visit, done.outcome)))
