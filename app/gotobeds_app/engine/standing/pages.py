"""The pages of Ebba's notes, one per patron's way (docs/systems/engine.md, "Patrons"): which entries are on each page, how many
of its pieces are written, and whether its finishing piece is. Derived from the save and the grimoire, never stored.
Whether a way can still be finished is `standing/ways.py`'s."""

from ..content import Entry
from ..state import State
from ..world import World


def way_patrons(world: World) -> tuple[str, ...]:
    """Every patron with a way's page, in the order their first entry is listed."""
    return tuple(dict.fromkeys(e.about[1] for e in world.content.grimoire.entries if e.about[0] == "way"))


def pieces(world: World, patron: str) -> tuple[Entry, ...]:
    """The entries on `patron`'s way's page, in data order."""
    return tuple(e for e in world.content.grimoire.entries if e.about == ("way", patron))


def progress(state: State, world: World, patron: str) -> tuple[int, int]:
    """(pieces written, pieces to write in all) on `patron`'s page; Ebba's own count in neither."""
    written = {x for x, _ in state.learned}
    todo = [e for e in pieces(world, patron) if e.learned is not None and (not e.counts_when_learned or e.id in written)]
    return sum(1 for e in todo if e.id in written), len(todo)


WAY_STATES = ("unstarted", "started", "finished")
"""How far a way has come, for a `when` on `way`: no piece written, a piece written, its finishing piece written."""


def way_state(state: State, world: World, patron: str) -> str:
    """Where `patron`'s way stands among `WAY_STATES`."""
    end = finishing_piece(world, patron)
    if end is not None and any(x == end.id for x, _ in state.learned):
        return "finished"
    return "started" if progress(state, world, patron)[0] > 0 else "unstarted"


def finishing_piece(world: World, patron: str) -> Entry | None:
    """The entry marked `finishes` on `patron`'s page, or None."""
    return next((e for e in pieces(world, patron) if e.finishes), None)
