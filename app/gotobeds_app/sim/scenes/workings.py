"""Work hard, write nothing (docs/decisions/marsh.md, "The Assessor reads the chalk"): the schedule of a player who
takes the forbidden work and never writes a name on Ebba's list. `working_aims` is its aim per visit; `paced` spaces its
owed workings across the weeks so the church door's readings stick in the weeks before one of Cobb's visits
(`assessor.py`)."""

import random

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, Slot, State, Visit, When, World, call_work, forget_work, level_now, night_work
from gotobeds_app.engine.standing.blank_list import entries

from ..players import Player
from ..branches.placed import LET_GO, placed_days
from ..branches.steer import Aim, once_per_state, steered

FORBIDDEN = ("works", "calls", "forgets")
"""What a reply may owe for the policy to take it: a keeping, a calling back or a forgetting."""


def naming(world: World) -> frozenset[tuple[str, str]]:
    """Each (visit, result) a list entry's `learned` waits on: a result that may write a name on Ebba's list."""
    out: set[tuple[str, str]] = set()
    for e in entries(world):
        if isinstance(e.learned, When):
            out |= {(c.beat, s) for c in e.learned.conditions if c.beat is not None for s in c.states}
    return frozenset(out)


def _worked(visit: Visit, names: frozenset[tuple[str, str]]) -> str:
    """The first outcome of `visit` that owes forbidden work and writes no name; else the first that owes no releasing
    and writes no name; else the let-go aim."""
    quiet = [o for o in visit.on_outcome if (visit.id, o) not in names]
    found = (*(o for o in quiet if any(getattr(visit.on_outcome[o], f) is not None for f in FORBIDDEN)),
             *(o for o in quiet if visit.on_outcome[o].releases is None))
    return found[0] if found else LET_GO[visit.kind]


def working_aims(world: World) -> dict[str, str]:
    """Each counter visit placed before the ending day, with the outcome the policy serves it."""
    end = world.content.endings.day if world.content.endings is not None else max(placed_days(world).values(), default=0)
    days, names = placed_days(world), naming(world)
    return {v.id: _worked(v, names) for v in world.content.visits if v.kind in LET_GO and days.get(v.id, end) < end}


def _reading_days(world: World, after: int, before: int) -> list[int]:
    """The church door's reading days after `after` and before `before`."""
    water, out, day = world.calendar.water, list[int](), after
    while water is not None and (day := world.calendar.next_start(day, water.read_on) or before) < before:
        out.append(day)
    return out


def _margin(state: State, world: World) -> int:
    """This week's workings so far, less its releasings (each releasing cancels one), since the last reading."""
    water = world.calendar.water
    since = max((0, *_reading_days(world, 0, state.day + 1))) if water is not None else 0
    week = [kind for day, kind in state.workings if day >= since]
    return len(week) - 2 * week.count("releasing")


def _deferred(state: State, world: World, level: int, on: int) -> frozenset[str]:
    """The visits whose owed working waits for a later week: due on or after the next reading, while this week already
    sticks or a stuck week now would bring Cobb past `level` before his visit on day `on`. Only at night: by day the
    player still sources and makes what the working will need."""
    left = _reading_days(world, state.day, on)
    if not left or state.slot is not Slot.NIGHT:
        return frozenset()
    want = level - level_now(state, world) >= len(left) and _margin(state, world) < 1
    listed = (*night_work(state, world), *call_work(state, world), *forget_work(state, world))
    return frozenset() if want else frozenset(w.visit for w in listed if (w.due or on) >= left[0])


def paced(aims: tuple[Aim, ...], level: int, on: int) -> Player:
    """The steered player of `aims`, its owed workings spaced so the readings stick only as late as they can and still
    bring Cobb to `level` on day `on`; a working due before the next reading is done in its week whatever it brings."""
    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        later = _deferred(state, world, level, on)
        held = tuple((v, "owed") for v in sorted(later))
        return steered((*held, *(a for a in aims if a[0] not in later)), walks=False)(state, library, world, rng)

    return once_per_state(player)
