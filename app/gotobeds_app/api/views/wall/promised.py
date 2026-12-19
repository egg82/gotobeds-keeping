"""What a commission promised, in the words the wall note, the letting-go sheet and the day's-end and wait lists share."""
from typing import Literal

from pydantic import BaseModel

from .... import engine


class PromiseView(BaseModel):
    kind: Literal["keeping", "remedy", "releasing", "calling", "forgetting"]
    """What was promised: a keeping or a remedy, named as content names it; or the work of releasing, calling back or
    forgetting."""
    phrase: str
    """The words for it: the name of a keeping or remedy ("Kit's keeping", "Camphor ointment"), else the verb and the thing
    ("releasing the miller's girl's keeping", "forgetting her brother"), a releasing that lets out
    only part of a keeping naming that part. The card capitalises the verb and puts "owed" after
    a keeping or remedy; the sheet and the lists use it as it stands."""


def _ring(world: engine.World, ring: str | None) -> engine.Ring:
    return next(r for r in world.content.rings if r.id == ring)


def promise_view(world: engine.World, entry: engine.Open) -> PromiseView | None:
    """The promise `entry` holds, None for a commission nothing was promised on (or a forgetting case with no `named`, which
    the content test refuses)."""
    if entry.owes is not None:
        return PromiseView(kind="remedy", phrase=next(r.name for r in world.content.remedies if r.id == entry.owes))
    if entry.works is not None:
        return PromiseView(kind="keeping", phrase=_ring(world, entry.works).name)
    if entry.releases is not None:
        release = world.releases[entry.releases]
        ring = _ring(world, release.ring)
        return PromiseView(kind="releasing", phrase=release.card.promise if release.card is not None else f"releasing {ring.in_sentence or ring.name}")
    if entry.calls is not None:
        ring = _ring(world, world.callings[entry.calls].ring)
        return PromiseView(kind="calling", phrase=f"calling back {ring.in_sentence or ring.name}")
    named = None if entry.forgets is None else world.forgettings[entry.forgets].named
    return None if named is None else PromiseView(kind="forgetting", phrase=f"forgetting {named}")
