"""Releasing a keeping in the back room (docs/decisions.md, "What the workings cost, and why each cost bites" and "A
releasing is paid in the morning it sleeps through"): a commission owed a releasing (`Open.releases`) is done at night
by unthreading charms off its ring, which takes the whole night and costs the next morning's sleep.

`Unthread(visit, charms)`: refusals, in order: `no_release` (no commission for `visit` is owed a releasing),
`already_asleep` (a stay-up already pays tomorrow's morning: a night spends at most one), then as
`Thread` is refused before the ring is read (`not_night`, `slot_closed`, `not_enough_hours`), then the case's own codes
(`world.World`'s `Release.unthread`; `unreleased` when the plan does not release, so the player tries again for
nothing). When it releases: the night's hours are spent; tomorrow's morning is slept through (`State.slept`, so the
morning is shut and its beats come in the afternoon); the commission leaves the ledger recording the case's `outcome`
id as the visit's result; the patron's trust moves by what the promise
met (`standing/patrons.py`); and a releasing that leaves nothing held ends the keeping: its ring leaves the wall,
recorded `"released"`. A partial releasing leaves the ring where it is.

`release_work(state, world)` lists every commission owed a releasing, in ledger order, with what it costs (its hours,
and the morning it sleeps through with the beats that morning would bring, which come in the afternoon instead) and
why `Unthread` would be refused before the ring is read. It is the listing the page offers and the unthread's commit
preview: what it shows is what `Unthread` does."""

from dataclasses import dataclass, replace

from ..commands import Unthread
from ..counter.visits import placed, visit_of
from ..day import Slot
from ..errors import Refused
from ..standing.patrons import kept
from ..state import Open, State
from ..world import Released, World
from .night import NIGHT_WORK_HOURS, spend_night
from .wall import hung


@dataclass(frozen=True)
class ReleaseWork:
    visit: str
    release: str
    """The unthreading case to play."""
    ring: str
    due: int
    hours: int
    sleeps: int
    """The day whose morning the shopkeeper sleeps through: always tomorrow."""
    later: tuple[str, ...]
    """The beats content places in that morning, in order: they come in its afternoon instead."""
    refused: str | None
    """Why `Unthread` would be refused before the ring is read, or None."""


def _owed(state: State, visit: str) -> Open | None:
    return next((o for o in state.ledger if o.visit == visit and o.releases is not None), None)


def _start(state: State, world: World, visit: str) -> tuple[Open, State]:
    entry = _owed(state, visit)
    if entry is None:
        raise Refused("no_release")
    if state.day + 1 in state.slept:
        raise Refused("already_asleep")
    return entry, spend_night(state, world)


def _refusal(state: State, world: World, visit: str) -> str | None:
    try:
        _start(state, world, visit)
    except Refused as refused:
        return refused.reason
    return None


def release_work(state: State, world: World) -> tuple[ReleaseWork, ...]:
    return tuple(ReleaseWork(o.visit, o.releases, world.releases[o.releases].ring, o.due, NIGHT_WORK_HOURS, state.day + 1,
                             placed(world, state.day + 1, Slot.MORNING), _refusal(state, world, o.visit))
                 for o in state.ledger if o.releases is not None)


def _sleep(state: State) -> State:
    return replace(state, slept=(*state.slept, state.day + 1), workings=(*state.workings, (state.day, "releasing")))


def _end_keeping(state: State, ring: str) -> State:
    current = hung(state, ring)
    if current is None:
        return state
    return replace(state, wall=tuple(h for h in state.wall if h is not current),
                   released=(*state.released, (ring, "released")))


def unthread(state: State, world: World, command: Unthread) -> State:
    entry, after = _start(state, world, command.visit)
    case = world.releases[entry.releases or ""]
    done: Released = case.unthread(command.charms)
    after = _sleep(after) if done.partial else _end_keeping(_sleep(after), case.ring)
    visit = visit_of(world, entry.visit)
    if visit is not None and entry.outcome is not None:
        after = kept(after, world, visit, visit.on_outcome[entry.outcome].meets)
    return replace(after, ledger=tuple(o for o in after.ledger if o is not entry),
                   results=(*after.results, (entry.visit, done.outcome)))
