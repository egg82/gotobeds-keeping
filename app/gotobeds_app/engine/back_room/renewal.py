"""Renewing a keeping from the wall (story bible, Magic rules, "The worker pays": a keeping in place must be renewed
each year, at the same price): a ring hanging slack is tied again at night, one tap with no threading to play, and its
next year is paid (docs/decisions/workings.md, "A keeping slackens, then gives way"). The worker who tied it first need
not be the one who renews it.

`Renew(ring)`: refusals, in order: `no_renewal` (`ring` is not on the wall, hangs tight: before its due day nothing
needs renewing, or the shopkeeper chose to let it give way, `Hung.let_lapse`), then as `Thread` is refused before the ring is read (`not_night`, `slot_closed`, `not_enough_hours`).
Accepted: the night's hours are spent, one keeping is paid for at `keeping_price` (`standing/costs.py`) and the ring is
due when its date next comes round (`wall.py`). No commission is involved, so no trust moves.

`renewals(state, world)` lists every slack ring on the wall not chosen to give way, in wall order, with what renewing it costs and why `Renew`
would be refused (None when it would be accepted). It is the listing the wall offers, and what it shows is what `Renew`
does. `night_renewals(state, world)` is those of them the night's work lists too: a ring whose last renewable night
(`holds_through`) falls in the week strip's `WEEK_DAYS` from today. The back room's "work waiting" step counts that same set."""

from dataclasses import dataclass

from ..commands import Renew
from ..errors import Refused
from ..standing.costs import keeping_price, pay_keeping
from ..state import Hung, State
from ..supply.schedule import WEEK_DAYS
from ..world import World
from .night import NIGHT_WORK_HOURS, spend_night
from .wall import holds_through, hung, is_due, renew
from ..endings.after import frozen


@dataclass(frozen=True)
class Renewal:
    ring: str
    hours: int
    years: int
    """What renewing it costs: the next keeping's price."""
    refused: str | None
    """Why `Renew` would be refused, or None."""
    night_work: bool
    """The night's work lists it: its last renewable night falls in the week strip's week."""


def _start(state: State, world: World, ring_id: str) -> State:
    """`state` with the night's hours spent, or Refused."""
    current = hung(state, ring_id)
    if current is None or not is_due(state, current) or current.let_lapse:
        raise Refused("no_renewal")
    return spend_night(state, world)


def _refusal(state: State, world: World, ring_id: str) -> str | None:
    try:
        _start(state, world, ring_id)
    except Refused as refused:
        return refused.reason
    return None


def in_week(state: State, world: World, ring: Hung) -> bool:
    """The ring's last renewable night (`holds_through`) falls in the week strip's `WEEK_DAYS` from today."""
    through = holds_through(world, ring)
    return through is not None and through <= state.day + WEEK_DAYS - 1


def renewals(state: State, world: World) -> tuple[Renewal, ...]:
    if frozen(state):
        return ()
    return tuple(Renewal(h.ring, NIGHT_WORK_HOURS, keeping_price(state), _refusal(state, world, h.ring), in_week(state, world, h))
                 for h in state.wall if is_due(state, h) and not h.let_lapse)


def night_renewals(state: State, world: World) -> tuple[Renewal, ...]:
    return tuple(r for r in renewals(state, world) if r.night_work)


def renew_ring(state: State, world: World, command: Renew) -> State:
    return renew(pay_keeping(_start(state, world, command.ring)), world, command.ring)
