"""The scenes that ride along on a played day's morning after everything else (`content.Riding`): each comes when its own
`when` holds, so a sign waits for its condition and a `once` condition keeps it from coming twice (docs/decisions.md,
"A regular's sign rides along when its condition first holds"). One with a `villager` rides only on a played day that
has a visit or scene of theirs, which is that regular's visit."""

from ..content import Riding
from ..world import World


def _cast(world: World, beat: str) -> tuple[str, ...]:
    visit = world.content.visit_by_id.get(beat)
    if visit is not None:
        return (visit.villager,)
    scene = world.content.scene_by_id.get(beat)
    return () if scene is None else scene.cast


def _here(world: World, day: int, ride: Riding) -> bool:
    if ride.villager is None:
        return True
    return any(ride.villager in _cast(world, b) for d in world.content.days.played if d.day == day
               for beats in d.beats.values() for b in beats)


def riding(world: World, day: int) -> tuple[str, ...]:
    """The riding scenes that may come on played day `day`'s morning, in data order."""
    known = world.content.riding_by_day.get(day)
    if known is None:
        known = world.content.riding_by_day[day] = tuple(r.scene for r in world.content.days.riding if _here(world, day, r))
    return known
