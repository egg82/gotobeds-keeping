"""Where a beat stands on the ledger and in the results recorded, apart from the rest of a `when` (`beat_state.py`), so
the ending rule can read a beat without importing what reads the ending."""

from ..state import State
from ..world import World


def standing(state: State, beat: str) -> str:
    """`"owed"` or `"open"` while `beat` is on the ledger (owed work, or undiagnosed); else the last result it recorded;
    else `"unmet"`."""
    entry = next((o for o in state.ledger if o.visit == beat), None)
    if entry is not None:
        return "owed" if entry.promised else "open"
    return next((r for b, r in reversed(state.results) if b == beat), "unmet")


def second_of(world: World, beat: str) -> str | None:
    """The visit that offers `beat` again (`Visit.second_chance_of`), or None."""
    return next((v.id for v in world.content.visits if v.second_chance_of == beat), None)


def stands(state: State, world: World, beat: str) -> str:
    """`standing`, except that a beat left unmet or unserved stands as the visit offering it again does, once that has a
    standing of its own: what waits on the first visit's result also holds for the second's."""
    now = standing(state, beat)
    again = second_of(world, beat) if now in ("unmet", "left") else None
    later = standing(state, again) if again is not None else "unmet"
    return now if later == "unmet" else later
