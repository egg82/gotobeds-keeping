"""The rings on the back-room wall (story bible, Magic rules, "The worker pays" and "It holds only while someone can't
let go"): every keeping in place is a ring on a peg, tight until the day its paid year ends, so the player reads upkeep
off the wall instead of remembering it.

A visit's `hangs` rings go on the wall as the visit leaves the counter (served, let go, or let go with the slot), due
on the first day on or after that day that is the ring's `due` date, held by the ring's content `holders`. A ring hung
this way was paid for by whoever worked it before, so a dead worker's keeping runs to the end of its paid year like
any other. A renewal makes the ring due the next time its date comes round after today: tied on or after the due day,
that is a year on; tied before it, it is the day the ring was already due, so an early renewal changes nothing on the
wall and its years buy nothing (docs/decisions.md, "What the workings cost, and why each cost bites").

From its due day the ring hangs slack, and it holds slack through `holds_through`, `SLACK_DAYS` days in all; on entering
any later day unrenewed it gives way (`give_way`): it leaves the wall and `State.released` records it `"lapsed"`. A
keeping also ends when its last holder lets go (`let_go`), recorded `"let_go"`; one holder of two letting go changes
nothing on the wall (docs/decisions.md, "A keeping slackens, then gives way")."""

from dataclasses import replace

from ..content import Ring, Visit
from ..state import Hung, State
from ..world import World

SLACK_DAYS = 4
"""Days a ring hangs slack, its due day first, before it gives way: a tuning number under #64, not yet playtested. Any
four days hold one of Josiah's cart days, so a renewal's ingredient can always arrive in time."""


def ring_of(world: World, ring_id: str) -> Ring:
    return next(r for r in world.content.rings if r.id == ring_id)


def hung(state: State, ring_id: str) -> Hung | None:
    return next((h for h in state.wall if h.ring == ring_id), None)


def is_due(state: State, ring: Hung) -> bool:
    """From its due day the ring hangs slack and needs renewing; before it, it is tight."""
    return state.day >= ring.due


def holds_through(ring: Hung) -> int:
    """The last day the ring holds unrenewed: it gives way as the day after begins."""
    return ring.due + SLACK_DAYS - 1


def hang(state: State, world: World, visit: Visit) -> State:
    """`state` with each of `visit`'s rings not already on the wall hung on it."""
    added = tuple(Hung(r, world.calendar.next_on(state.day, *ring_of(world, r).due), ring_of(world, r).holders)
                  for r in visit.hangs if hung(state, r) is None)
    return replace(state, wall=(*state.wall, *added)) if added else state


def renew(state: State, world: World, ring_id: str) -> State:
    """`state` after the ring is tied again tonight: hung if it was not on the wall, due when its date next comes round.
    Its holders stay as they were; a ring tied fresh is held by its content `holders`."""
    ring = ring_of(world, ring_id)
    current = hung(state, ring_id)
    due = world.calendar.next_on(state.day + 1, *ring.due)
    if current is None:
        return replace(state, wall=(*state.wall, Hung(ring_id, due, ring.holders)))
    return replace(state, wall=tuple(replace(h, due=due) if h is current else h for h in state.wall))


def giving_way(state: State, day: int) -> tuple[Hung, ...]:
    """The rings that give way on entering `day`: those it finds past their last day, the earliest last day first, wall
    order within a day."""
    return tuple(sorted((h for h in state.wall if holds_through(h) < day), key=holds_through))


def give_way(state: State) -> State:
    """On entering a day: every ring past its last day leaves the wall, recorded `"lapsed"`."""
    gone = giving_way(state, state.day)
    if not gone:
        return state
    return replace(state, wall=tuple(h for h in state.wall if h not in gone),
                   released=(*state.released, *((h.ring, "lapsed") for h in gone)))


def let_go(state: State, ring_id: str, holder: str) -> State:
    """`state` once `holder` lets go of the keeping `ring_id`: no longer among its holders, and when none is left the
    ring leaves the wall, recorded `"let_go"`. Unchanged when the ring is not hung or `holder` does not hold it."""
    current = hung(state, ring_id)
    if current is None or holder not in current.holders:
        return state
    left = tuple(h for h in current.holders if h != holder)
    if left:
        return replace(state, wall=tuple(replace(h, holders=left) if h is current else h for h in state.wall))
    return replace(state, wall=tuple(h for h in state.wall if h is not current),
                   released=(*state.released, (ring_id, "let_go")))
