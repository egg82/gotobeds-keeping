"""Releasing a keeping in the back room (docs/decisions/workings.md, "What the workings cost, and why each cost bites"
and "A releasing is paid in the morning it sleeps through"): a commission owed a releasing (`Open.releases`) is done at
night by unthreading charms off its ring, which takes the whole night and costs the next morning's sleep.

`Unthread(visit, charms)`: refusals, in order: `no_release` (no commission for `visit` is owed a releasing),
`already_asleep` (a stay-up already pays tomorrow's morning: a night spends at most one), then as
`Thread` is refused before the ring is read (`not_night`, `slot_closed`, `not_enough_hours`), then the case's own codes
(`world.World`'s `Release.unthread`; `unreleased` when the plan does not release, so the player tries again for
nothing). When it releases: the night's hours are spent; tomorrow's morning is slept through (`State.slept`, so the
morning is shut and its beats come in the afternoon); the commission leaves the ledger recording the case's `outcome`
id as the visit's result; the patron's trust moves by what the promise
met (`standing/patrons.py`); the term taken for it is paid
(`counter/terms.py`); and a releasing that leaves nothing held ends the keeping: its ring leaves the wall,
recorded `"released"`. A partial releasing leaves the ring where it is, let out: its charms off the cord and its
subjects settled (`Hung.off`, `Hung.settled`), which the next releasing on it opens from.

`release_work(state, world)` lists every commission owed a releasing, in ledger order, with how its ring hangs now
(the charms off it and the subjects settled by earlier releasings), what it costs (its hours,
and the morning it sleeps through with the beats that morning would bring, which come in the afternoon instead) and
why `Unthread` would be refused before the ring is read, and whether it plays in one tap. It is the listing the page offers and the unthread's commit
preview: what it shows is what `Unthread` does."""

from dataclasses import dataclass

from ..commands import Unthread
from ..counter import terms
from ..counter.order import placed
from ..counter.visits import visit_of
from ..day import Slot
from ..errors import Refused
from ..standing.patrons import kept
from ..state import Open, State, replace
from ..world import Released, World
from .night import NIGHT_WORK_HOURS, spend_night
from .wall import hung
from ..endings.after import frozen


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
    off: tuple[str, ...] = ()
    """The charms earlier releasings took off the ring's cord (`Hung.off`): the case opens without them."""
    settled: tuple[str, ...] = ()
    """The subjects earlier releasings freed for good (`Hung.settled`): the case opens with them settled."""
    one_tap: bool = False
    """From the ring as it hangs, it plays in one tap (`Release.one_tap`): `Unthread` with no charms does it."""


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


def _work(state: State, world: World, entry: Open, release: str) -> ReleaseWork:
    ring = world.releases[release].ring
    current = hung(state, ring)
    off, settled = ((), ()) if current is None else (current.off, current.settled)
    return ReleaseWork(entry.visit, release, ring, entry.due, NIGHT_WORK_HOURS, state.day + 1,
                       placed(world, state.day + 1, Slot.MORNING), _refusal(state, world, entry.visit),
                       off, settled, world.releases[release].one_tap(off, settled))


def release_work(state: State, world: World) -> tuple[ReleaseWork, ...]:
    if frozen(state):
        return ()
    return tuple(_work(state, world, o, o.releases) for o in state.ledger if o.releases is not None)


def board_shown(state: State, world: World) -> bool:
    """Some done releasing opened on its board, read from `State.results` alone: what the page drew was the ring as it
    hung, and a releasing that plays in one tap takes off a set that is the same whenever it is done, so each ring's done
    cases are replayed in order from a fresh cord until one that is not one tap, which showed its board. What the player
    took off in a board they played is not recorded, and nothing after it is needed."""
    cases = {r.outcome: r for r in world.releases.values()}
    hanging: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {}
    for _, result in state.results:
        release = cases.get(result)
        if release is None:
            continue
        off, settled = hanging.get(release.ring, ((), ()))
        if not release.one_tap(off, settled):
            return True
        done = release.unthread((), off, settled)
        hanging[release.ring] = (*off, *done.taken), (*settled, *(f for f in done.frees if f not in settled))
        if not done.partial:
            del hanging[release.ring]
    return False


def _sleep(state: State) -> State:
    return replace(state, slept=(*state.slept, state.day + 1), workings=(*state.workings, (state.day, "releasing")))


def _let_out(state: State, ring: str, charms: tuple[str, ...], frees: tuple[str, ...]) -> State:
    current = hung(state, ring)
    if current is None:
        return state
    settled = (*current.settled, *(s for s in frees if s not in current.settled))
    out = replace(current, off=(*current.off, *charms), settled=settled)
    return replace(state, wall=tuple(out if h is current else h for h in state.wall))


def _end_keeping(state: State, ring: str) -> State:
    current = hung(state, ring)
    if current is None:
        return state
    return replace(state, wall=tuple(h for h in state.wall if h is not current),
                   released=(*state.released, (ring, "released")))


def unthread(state: State, world: World, command: Unthread) -> State:
    entry, after = _start(state, world, command.visit)
    case = world.releases[entry.releases or ""]
    ring = hung(state, case.ring)
    done: Released = case.unthread(command.charms, *((ring.off, ring.settled) if ring else ((), ())))
    after = (_let_out(_sleep(after), case.ring, done.taken, done.frees) if done.partial
             else _end_keeping(_sleep(after), case.ring))
    visit = visit_of(world, entry.visit)
    if visit is not None and entry.outcome is not None:
        after = kept(after, world, visit, visit.on_outcome[entry.outcome])
    after = terms.pay(after, world, entry)
    return replace(after, ledger=tuple(o for o in after.ledger if o is not entry),
                   results=(*after.results, (entry.visit, done.outcome)))
