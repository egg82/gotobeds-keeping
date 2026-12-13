"""The rings on the back-room wall (story bible, Magic rules, "The worker pays" and "It holds only while someone can't
let go"): every keeping in place is a ring on a peg, tight until the day its paid year ends, so the player reads upkeep
off the wall instead of remembering it.

A visit's `hangs` rings go on the wall as the visit leaves the counter (served, let go, or let go with the slot), due
on the first day on or after that day that is the ring's `due` date, held by the ring's content `holders`. A ring hung
this way was paid for by whoever worked it before, so a dead worker's keeping runs to the end of its paid year like
any other. A ring the shopkeeper threads fresh is paid a year at a time from that night: it falls due on the night's
date a year on (1 March for a ring tied on 29 February), whatever it was asked for (story bible, Magic rules, "The
worker pays"). A renewal makes the ring due the next time its own date comes round after today: tied on or after the
due day, that is a year on; tied before it, it is the day the ring was already due, so an early renewal changes nothing
on the wall and its years buy nothing (docs/decisions/workings.md, "What the workings cost, and why each cost bites").

From its due day the ring hangs slack, and it holds slack through `holds_through`, its content `slack` days in all
(`SLACK_DAYS` when it names none); on entering
any later day unrenewed it gives way (`give_way`): it leaves the wall and `State.released` records it `"lapsed"`. A
keeping also ends when its last holder lets go (`let_go`), recorded `"let_go"`; one holder of two letting go changes
nothing on the wall (docs/decisions/workings.md, "A keeping slackens, then gives way")."""

from datetime import date

from ..content import Ring, Visit
from ..errors import Refused
from ..state import Hung, State, replace
from ..world import World

SLACK_DAYS = 4
"""Days a ring hangs slack, its due day first, before it gives way, unless its content names its own `slack`: a tuning
number under #64, not yet playtested. Any four days hold one of Josiah's cart days, so a renewal's ingredient can always
arrive in time."""


def ring_of(world: World, ring_id: str) -> Ring:
    return next(r for r in world.content.rings if r.id == ring_id)


def hung(state: State, ring_id: str) -> Hung | None:
    return next((h for h in state.wall if h.ring == ring_id), None)


RING_STATES = ("unhung", "hung", "lapsed", "let_go", "released")
"""Where a ring stands, for a `when` on `ring`: never hung, on the wall, or how its keeping ended (`State.released`)."""


def ring_state(state: State, ring_id: str) -> str:
    """Where ring `ring_id` stands among `RING_STATES`: on the wall wins over an earlier ending."""
    if hung(state, ring_id) is not None:
        return "hung"
    return next((how for r, how in reversed(state.released) if r == ring_id), "unhung")


def threading_of(world: World, ring_id: str) -> str:
    """The ring threading case that ties the ring a commission owes; Refused `no_renewal` for a ring with none (a calling
    back, or a ring only ever renewed from the wall)."""
    threading = ring_of(world, ring_id).threading
    if threading is None:
        raise Refused("no_renewal")
    return threading


def is_due(state: State, ring: Hung) -> bool:
    """From its due day the ring hangs slack and needs renewing; before it, it is tight. A ring with no due date never is."""
    return ring.due is not None and state.day >= ring.due


def slack_days(world: World, ring_id: str) -> int:
    """Days the ring hangs slack before it gives way: its content `slack`, else `SLACK_DAYS`."""
    slack = ring_of(world, ring_id).slack
    return SLACK_DAYS if slack is None else slack


def holds_through(world: World, ring: Hung) -> int | None:
    """The last day the ring holds unrenewed: it gives way as the day after begins. None for a ring with no due date,
    which holds for good."""
    return None if ring.due is None else ring.due + slack_days(world, ring.ring) - 1


def hanging(state: State, world: World, ring_id: str) -> Hung:
    """Ring `ring_id` as it hangs on the wall, or as a visit's `hangs` would hang it today when it is not there yet."""
    on_wall = hung(state, ring_id)
    if on_wall is not None:
        return on_wall
    ring = ring_of(world, ring_id)
    return Hung(ring_id, None if ring.due is None else world.calendar.next_on(state.day, *ring.due), ring.holders)


def hang(state: State, world: World, visit: Visit) -> State:
    """`state` with each of `visit`'s rings not already on the wall hung on it."""
    added = tuple(hanging(state, world, r) for r in visit.hangs if hung(state, r) is None)
    return replace(state, wall=(*state.wall, *added)) if added else state


def _date(world: World, day: int) -> tuple[int, int]:
    """Game day `day` as a (month, day) that comes round every year: 29 February reads as 1 March."""
    on = world.calendar.date_of(day)
    return (3, 1) if (on.month, on.day) == (2, 29) else (on.month, on.day)


def _year_on(world: World, day: int) -> int:
    """The game day a year after `day`, on its date (1 March for 29 February)."""
    on = world.calendar.date_of(day)
    month, of = _date(world, day)
    return day + (date(on.year + 1, month, of) - on).days


def renew(state: State, world: World, ring_id: str) -> State:
    """`state` after the ring is tied tonight. Tied fresh, it is hung due on tonight's date a year on, held by its content
    `holders`; tied again, it is due when its own date next comes round, its holders as they were."""
    ring = ring_of(world, ring_id)
    due = tied_due(state, world, ring_id)
    current = hung(state, ring_id)
    if current is None:
        return replace(state, wall=(*state.wall, Hung(ring_id, due, ring.holders)))
    return replace(state, wall=tuple(replace(h, due=due) if h is current else h for h in state.wall))


def tied_due(state: State, world: World, ring_id: str) -> int:
    """The day the ring is due once it is tied tonight, the day `renew` hangs it for: the term a threading shows before
    it is done. Refused `no_renewal` for a calling back."""
    if ring_of(world, ring_id).calling_back:
        raise Refused("no_renewal")
    current = hung(state, ring_id)
    if current is None:
        return _year_on(world, state.day)
    return state.day if current.due is None else world.calendar.next_on(state.day + 1, *_date(world, current.due))


def giving_way(state: State, world: World, day: int) -> tuple[tuple[int, Hung], ...]:
    """The rings that give way on entering `day`, each with its last day: those it finds past it, the earliest last day
    first, wall order within a day. A ring with no due date never does."""
    return tuple(sorted(((last, h) for h in state.wall if (last := holds_through(world, h)) is not None and last < day),
                        key=lambda pair: pair[0]))


def give_way(state: State, world: World) -> State:
    """On entering a day: every ring past its last day leaves the wall, recorded `"lapsed"`."""
    gone = tuple(h for _, h in giving_way(state, world, state.day))
    if not gone:
        return state
    return replace(state, wall=tuple(h for h in state.wall if h not in gone),
                   released=(*state.released, *((h.ring, "lapsed") for h in gone)))


def choose_lapse(state: State, ring_id: str | None) -> State:
    """`state` once the shopkeeper chose to let ring `ring_id` give way (`Hung.let_lapse`); unchanged when it is None or not
    hung."""
    if ring_id is None:
        return state
    return replace(state, wall=tuple(replace(h, let_lapse=True) if h.ring == ring_id else h for h in state.wall))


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
