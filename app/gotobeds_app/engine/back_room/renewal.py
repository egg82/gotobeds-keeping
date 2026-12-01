"""Renewing a keeping from the wall (story bible, Magic rules, "The worker pays": a keeping in place must be renewed
each year, at the same price): a ring hanging slack is threaded again at night, as any keeping is, and its next year
is paid. The worker who tied it first need not be the one who renews it.

`Renew(ring, charms)`: refusals, in order: `no_renewal` (`ring` is not on the wall, or hangs tight: before its due day
nothing needs renewing), then as `Thread` is refused before the ring is read (`not_night`, `slot_closed`,
`not_enough_hours`), then the ring's own codes (`slack` when the ring does not hold, so the player tries again for
nothing). When the ring holds: the night's hours are spent, one keeping is paid for at `keeping_price`
(`standing/costs.py`) and the ring is due when its date next comes round (`wall.py`). No commission is involved, so no
trust moves.

`renewals(state, world)` lists every slack ring on the wall, in wall order, with what renewing it would cost and why
`Renew` would be refused before the ring is read (None when it would be accepted given a ring that holds). It is the
listing the wall offers, and what it shows is what `Renew` does."""

from dataclasses import dataclass

from ..commands import Renew
from ..errors import Refused
from ..standing.costs import keeping_price
from ..state import State
from ..world import World
from .night import NIGHT_WORK_HOURS, spend_night, tie
from .wall import hung, is_due, threading_of
from ..endings.after import frozen


@dataclass(frozen=True)
class Renewal:
    ring: str
    threading: str
    """The ring threading case to play: the ring's own."""
    hours: int
    years: int
    """What tying it off costs: the next keeping's price."""
    refused: str | None
    """Why `Renew` would be refused before the ring is read, or None."""


def _start(state: State, world: World, ring_id: str) -> State:
    """`state` with the night's hours spent, or Refused before the ring is read."""
    current = hung(state, ring_id)
    if current is None or not is_due(state, current):
        raise Refused("no_renewal")
    return spend_night(state, world)


def _refusal(state: State, world: World, ring_id: str) -> str | None:
    try:
        _start(state, world, ring_id)
    except Refused as refused:
        return refused.reason
    return None


def renewals(state: State, world: World) -> tuple[Renewal, ...]:
    if frozen(state):
        return ()
    return tuple(Renewal(h.ring, threading_of(world, h.ring), NIGHT_WORK_HOURS, keeping_price(state),
                         _refusal(state, world, h.ring))
                 for h in state.wall if is_due(state, h))


def renew_ring(state: State, world: World, command: Renew) -> State:
    return tie(_start(state, world, command.ring), world, command.ring, command.charms)[1]
