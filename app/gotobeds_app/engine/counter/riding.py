"""The scenes that ride along on a played day's morning after everything else (`content.Riding`): each comes when its own
`when` holds, so a sign waits for its condition and a `once` condition keeps it from coming twice
(docs/decisions/marsh.md, "A regular's sign rides along when its condition first holds"). One with a `villager` rides
only on a played day where a visit or scene of theirs comes, which is that regular's visit, a pool customer's included:
one placed there whose `when` does not hold (an echo of an offer not turned down) is no visit of theirs. A pool echo
(`lapsing/pool_echo.py`) hangs on the villager its `pool` condition names and rides the other way, only on a day that
villager does not come: it waits, and the day still counts against its window."""

from ..content import Riding
from ..day import Slot
from ..passing.beat_state import comes
from ..state import State
from ..world import World
from .customers import coming, holding
from .lapsing.stays_away import barred
from .lapsing.pool_echo import pool_scenes


def cast_of(world: World, beat: str) -> tuple[str, ...]:
    """The villagers a visit or scene is of."""
    visit = world.content.visit_by_id.get(beat)
    if visit is not None:
        return (visit.villager,)
    scene = world.content.scene_by_id.get(beat)
    return () if scene is None else scene.cast


def _villager(world: World, ride: Riding) -> str | None:
    """The villager a riding scene hangs on: the one it names, else the one its `pool` condition names (a pool echo)."""
    return ride.villager or pool_scenes(world).get(ride.scene, (None,))[0]


def _placed(world: World, day: int, villager: str) -> tuple[str, ...]:
    return tuple(b for d in world.content.days.played if d.day == day
                 for beats in d.beats.values() for b in beats if villager in cast_of(world, b))


def _pool(state: State, world: World, day: int) -> frozenset[str]:
    """The villagers of the pool customers who come on `day`, in either front slot, that come to the counter."""
    held = holding(state, world)
    return frozenset(world.content.visit_by_id[v].villager for slot in (Slot.MORNING, Slot.AFTERNOON)
                     for v in coming(world, state.seed, day, slot, held, barred(state, world)) if comes(state, world, v))


def riding(world: World, day: int) -> tuple[tuple[Riding, str | None, tuple[str, ...]], ...]:
    """The riding scenes that may come on played day `day`'s morning, in data order, each with its villager and the beats
    of theirs placed that day (None and none for a scene with no villager)."""
    known = world.content.riding_by_day.get(day)
    if known is None:
        known = world.content.riding_by_day[day] = tuple(
            (r, who := _villager(world, r), () if who is None else _placed(world, day, who)) for r in world.content.days.riding)
    return known


def rides(state: State, world: World, day: int) -> tuple[str, ...]:
    """The riding scenes that come on played day `day`'s morning, in data order: one with no villager always, one with a
    villager when a visit or scene of theirs comes that day, placed or a pool customer, and a pool echo when none of its
    villager's does."""
    pool = _pool(state, world, day)
    here: dict[str | None, bool] = {}
    scenes: list[str] = []
    for ride, who, placed in riding(world, day):
        if who not in here:
            here[who] = who is None or who in pool or any(comes(state, world, b) for b in placed)
        if here[who] == (who == ride.villager):
            scenes.append(ride.scene)
    return tuple(scenes)
