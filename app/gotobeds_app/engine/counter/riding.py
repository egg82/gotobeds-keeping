"""The scenes that ride along on a played day's morning after everything else (`content.Riding`): each comes when its own
`when` holds, so a sign waits for its condition and a `once` condition keeps it from coming twice
(docs/decisions/marsh.md, "A regular's sign rides along when its condition first holds"). One with a `villager` rides
only on a played day where a visit or scene of theirs comes, which is that regular's visit: one placed there whose
`when` does not hold (an echo of an offer not turned down) is no visit of theirs."""

from ..content import Riding
from ..world import World


def _cast(world: World, beat: str) -> tuple[str, ...]:
    visit = world.content.visit_by_id.get(beat)
    if visit is not None:
        return (visit.villager,)
    scene = world.content.scene_by_id.get(beat)
    return () if scene is None else scene.cast


def _theirs(world: World, day: int, ride: Riding) -> tuple[str, ...] | None:
    if ride.villager is None:
        return None
    return tuple(b for d in world.content.days.played if d.day == day
                 for beats in d.beats.values() for b in beats if ride.villager in _cast(world, b))


def riding(world: World, day: int) -> tuple[tuple[str, tuple[str, ...] | None], ...]:
    """The riding scenes that may come on played day `day`'s morning, in data order, each with the beats placed that day
    of its villager, one of which must come for it to ride (None for a scene with no villager)."""
    known = world.content.riding_by_day.get(day)
    if known is None:
        rides = ((r.scene, _theirs(world, day, r)) for r in world.content.days.riding)
        known = world.content.riding_by_day[day] = tuple((s, t) for s, t in rides if t is None or t)
    return known
