"""Calling back in the back room (docs/decisions/workings.md, "What the workings cost, and why each cost bites" and "A
calling back is a sealed bottle"): a commission owed a calling back (`Open.calls`) is done at night by sealing a witch
bottle, which takes the whole night and costs the next keeping's price in years.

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
preview: `years` is `keeping_price`, the same function `CallBack` pays by.

A reply with `stays_until` keeps its calling on the listing after the commission lapses (design ruling on #225: Wat
leaves the band with you), through that day's night, with no due day (`CallWork.due` None). The lapse stands: the
visit's result is `"none"` until the calling is made, the patron's promise stays broken, and a call made then moves no
trust and pays nothing; it records the case's outcome as an on-time one does, which is what later visits key on. A stay holds
no days (`skip.py`) and can be let go (`counter/lapsing/let_it_go.py`)."""

from dataclasses import dataclass

from ..commands import CallBack
from ..counter import terms
from ..counter.visits import concluded, visit_of
from ..errors import Refused
from ..standing.costs import keeping_price, pay_calling_back
from ..state import Hung, Open, State, replace
from ..stock import take
from ..world import World
from .night import NIGHT_WORK_HOURS, spend_night
from .wall import hung, ring_of
from ..passing.kept import Kept
from ..endings.after import frozen


@dataclass(frozen=True)
class CallWork:
    visit: str
    calling: str
    """The calling case to play."""
    ring: str
    """The ring a calling back hangs on the wall."""
    due: int | None
    """The last day it may be done; None for a lapsed commission that stays (`Reply.stays_until`)."""
    stays_until: int | None
    """For a lapsed commission that stays, the last day (its night) it can still be called; None otherwise."""
    hours: int
    years: int
    """What sealing it costs: the next keeping's price."""
    refused: str | None
    """Why `CallBack` would be refused before the bottle is read, or None."""


def staying(state: State, world: World, day: int) -> tuple[Open, ...]:
    """The lapsed commissions still callable on `day` (today, or the day about to be entered): the visit's last result
    is `"none"`, or its commission falls due before `day`, and a reply of it has `stays_until` on or after `day`. None
    is on the ledger as `day` begins; `due` is `day`. One let go (`end_stay`) is not listed."""
    lapsing = {o.visit: o.outcome for o in state.ledger if o.due < day}
    on = {o.visit for o in state.ledger if o.due >= day}
    ended = _ended(state)
    return tuple(Open(v, day, outcome=key, calls=calls)
                 for v, key, until, calls in _stay_replies(world) if v not in on and v not in ended and day <= until
                 and (lapsing.get(v) == key or next((x for b, x in reversed(state.results) if b == v), "") == "none"))


def _ended(state: State) -> set[str]:
    """The visits whose stay was let go: their `"none"` is recorded twice (a visit with a stay is placed once, so a lapse
    never records it twice)."""
    seen, twice = set[str](), set[str]()
    for visit, result in state.results:
        if result == "none":
            (twice if visit in seen else seen).add(visit)
    return twice


def end_stay(state: State, visit: str) -> State:
    """`state` with the stay of `visit`, whose `"none"` is already recorded, let go: its object goes back with the lapse."""
    return replace(state, results=(*state.results, (visit, "none")))


_stays = Kept[None, tuple[tuple[str, str, int, str | None], ...]]()


def _stay_replies(world: World) -> tuple[tuple[str, str, int, str | None], ...]:
    """(visit, outcome, `stays_until`, `calls`) of every reply that stays, in data order; kept per content (`kept.py`)."""
    kept = _stays.of(world.content)
    found = kept.get(None)
    if found is None:
        found = tuple((v.id, key, r.stays_until, r.calls) for v in world.content.visits
                      for key, r in v.on_outcome.items() if r.stays_until is not None)
        kept[None] = found
    return found


def stay_ring(world: World, visit: str, until: int) -> str | None:
    """The ring that the stay of `visit` ending on night `until` is a calling of; None when no reply says so."""
    calling = next((c for v, _, u, c in _stay_replies(world) if v == visit and u == until and c is not None), None)
    return None if calling is None else world.callings[calling].ring


def stayed(state: State, world: World) -> tuple[Open, ...]:
    return staying(state, world, state.day)


def _owed(state: State, world: World, visit: str) -> Open | None:
    both = (*(o for o in state.ledger if o.calls is not None), *stayed(state, world))
    return next((o for o in both if o.visit == visit), None)


def _start(state: State, world: World, visit: str) -> tuple[Open, State]:
    entry = _owed(state, world, visit)
    if entry is None:
        raise Refused("no_calling")
    return entry, spend_night(state, world)


def _refusal(state: State, world: World, visit: str) -> str | None:
    try:
        _start(state, world, visit)
    except Refused as refused:
        return refused.reason
    return None


def _listed(state: State, world: World, o: Open, calling: str, due: int | None, stays: int | None = None) -> CallWork:
    return CallWork(o.visit, calling, world.callings[calling].ring or "", due, stays, NIGHT_WORK_HOURS, keeping_price(state),
                    _refusal(state, world, o.visit))


def stays_until(world: World, o: Open) -> int | None:
    """The last night `o`, a lapsed commission that stays, can be called; None when it has no such reply."""
    visit = visit_of(world, o.visit)
    return None if visit is None or o.outcome is None else visit.on_outcome[o.outcome].stays_until


def call_work(state: State, world: World) -> tuple[CallWork, ...]:
    if frozen(state):
        return ()
    return (*(_listed(state, world, o, o.calls, o.due) for o in state.ledger if o.calls is not None),
            *(_listed(state, world, o, o.calls, None, stays_until(world, o)) for o in stayed(state, world) if o.calls is not None))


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
    after = _hang(pay_calling_back(after), world, case.ring or "", calling)
    visit = visit_of(world, entry.visit)
    if entry in state.ledger:
        if visit is not None and entry.outcome is not None:
            after = concluded(after, world, visit, visit.on_outcome[entry.outcome])
        after = terms.pay(after, world, entry)
    return replace(after, ledger=tuple(o for o in after.ledger if o is not entry),
                   results=(*after.results, (entry.visit, done.outcome)))
