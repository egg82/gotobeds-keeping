"""The name content gives what a commission promised, for the wall note, the letting-go sheet and the day's-end list."""

from .... import engine


def ring_promised(world: engine.World, entry: engine.Open) -> str | None:
    """The name of the ring a promised keeping, releasing or calling back concerns; None for a remedy or a forgetting
    (a forgetting case has no name)."""
    if entry.works is not None:
        ring = entry.works
    elif entry.releases is not None:
        ring = world.releases[entry.releases].ring
    elif entry.calls is not None:
        ring = world.callings[entry.calls].ring
    else:
        return None
    return next((r.name for r in world.content.rings if r.id == ring), None)


def promised_name(world: engine.World, entry: engine.Open) -> str | None:
    """What the commission promised, by the name content gives it: the remedy's, else the ring's."""
    if entry.owes is not None:
        return next(r.name for r in world.content.remedies if r.id == entry.owes)
    return ring_promised(world, entry)
