"""The scenes that ride along on a played day's morning after everything else (`content.Riding`): each comes when its own
`when` holds, so a sign waits for its condition and a `once` condition keeps it from coming twice
(docs/decisions/marsh.md, "A regular's sign rides along when its condition first holds"). One with a `villager` rides
only on a played day where a visit or scene of theirs comes, which is that regular's visit, a pool customer's included:
one placed there whose `when` does not hold (an echo of an offer not turned down) is no visit of theirs."""

from ..content import Riding
from ..day import Slot
from ..passing.beat_state import comes
from ..state import State
from ..world import World
from .customers import coming, holding


def _cast(world: World, beat: str) -> tuple[str, ...]:
    visit = world.content.visit_by_id.get(beat)
    if visit is not None:
        return (visit.villager,)
    scene = world.content.scene_by_id.get(beat)
    return () if scene is None else scene.cast


def _placed(world: World, day: int, ride: Riding) -> tuple[str, ...]:
    return tuple(b for d in world.content.days.played if d.day == day
                 for beats in d.beats.values() for b in beats if ride.villager in _cast(world, b))


def _pool(state: State, world: World, day: int, villager: str) -> tuple[str, ...]:
    """The pool customers of `villager` who come on `day`, in either front slot."""
    held = holding(state, world)
    return tuple(v for slot in (Slot.MORNING, Slot.AFTERNOON) for v in coming(world, state.seed, day, slot, held)
                 if world.content.visit_by_id[v].villager == villager)


def riding(world: World, day: int) -> tuple[tuple[Riding, tuple[str, ...]], ...]:
    """The riding scenes that may come on played day `day`'s morning, in data order, each with the beats placed that day
    of its villager (none for a scene with no villager)."""
    known = world.content.riding_by_day.get(day)
    if known is None:
        known = world.content.riding_by_day[day] = tuple(
            (r, () if r.villager is None else _placed(world, day, r)) for r in world.content.days.riding)
    return known


def rides(state: State, world: World, day: int) -> tuple[str, ...]:
    """The riding scenes that come on played day `day`'s morning, in data order: one with no villager always, one with a
    villager when a visit or scene of theirs comes that day, placed or a pool customer."""
    return tuple(r.scene for r, placed in riding(world, day) if r.villager is None or any(
        comes(state, world, b) for b in (*placed, *_pool(state, world, day, r.villager))))
