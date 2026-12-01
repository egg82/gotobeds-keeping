"""The rings on the back-room wall (story bible, Magic rules, "The worker pays"): every keeping in place is a ring on a
peg, tight until the day it falls due, so the player reads upkeep off the wall instead of remembering it.

A visit's `hangs` rings go on the wall as the visit leaves the counter (served, let go, or let go with the slot), due
on the first day on or after that day that is the ring's `due` date. A renewal tied on or after a ring's due day makes
it due a year on, the next time its date comes round after today. A renewal tied before then changes nothing on the
wall: the year it pays for is already paid, so its years buy nothing (docs/decisions.md, "What the workings cost, and
why each cost bites")."""

from dataclasses import replace

from ..content import Ring, Visit
from ..state import Hung, State
from ..world import World


def ring_of(world: World, ring_id: str) -> Ring:
    return next(r for r in world.content.rings if r.id == ring_id)


def hung(state: State, ring_id: str) -> Hung | None:
    return next((h for h in state.wall if h.ring == ring_id), None)


def is_due(state: State, ring: Hung) -> bool:
    """From its due day on the ring needs renewing; before it, it is tight."""
    return state.day >= ring.due


def hang(state: State, world: World, visit: Visit) -> State:
    """`state` with each of `visit`'s rings not already on the wall hung on it."""
    added = tuple(Hung(r, world.calendar.next_on(state.day, *ring_of(world, r).due))
                  for r in visit.hangs if hung(state, r) is None)
    return replace(state, wall=(*state.wall, *added)) if added else state


def renew(state: State, world: World, ring_id: str) -> State:
    """`state` after the ring is tied again tonight: hung if it was not on the wall, and due a year on if it was due."""
    ring = ring_of(world, ring_id)
    current = hung(state, ring_id)
    if current is not None and not is_due(state, current):
        return state
    renewed = Hung(ring_id, world.calendar.next_on(state.day + 1, *ring.due))
    if current is None:
        return replace(state, wall=(*state.wall, renewed))
    return replace(state, wall=tuple(renewed if h is current else h for h in state.wall))
