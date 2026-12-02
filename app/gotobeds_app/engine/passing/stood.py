"""Where a beat stands on the ledger and in the results recorded, apart from the rest of a `when` (`beat_state.py`), so
the ending rule can read a beat without importing what reads the ending."""

from ..content import Visit
from ..state import State
from ..world import World
from .kept import PerState

OFFERED_AGAIN = frozenset({"unmet", "left"})
"""The states of a first ask visit in which its second chance may come."""


def standing(state: State, beat: str) -> str:
    """`"owed"` or `"open"` while `beat` is on the ledger (owed work, or undiagnosed); else the last result it recorded;
    else `"unmet"`."""
    return _stood(state).get(beat, "unmet")


_stood_kept = PerState[str, str]()


def _stood(state: State) -> dict[str, str]:
    """Every beat's standing but `"unmet"`, worked out once per state (`kept.py`); with none, it is worked out again,
    which costs nothing."""
    found = _stood_kept.of(state)
    if not found:
        found.update((b, r) for b, r in state.results)
        for o in reversed(state.ledger):
            found[o.visit] = "owed" if o.promised else "open"
    return found


def missed(first: Visit) -> frozenset[str]:
    """The states of `first` in which its second chance may come: for an ask visit `OFFERED_AGAIN`; for a diagnosis, left
    unserved (`none`) or answered with a remedy that does not meet its real problem, never turned down."""
    if first.kind == "ask":
        return OFFERED_AGAIN
    return frozenset({"none", *(o for o, r in first.on_outcome.items() if r.meets != "real_problem")})


def second_of(world: World, beat: str) -> str | None:
    """The visit that offers `beat` again (`Visit.second_chance_of`), or None."""
    return world.content.second_chance.get(beat)


def stands(state: State, world: World, beat: str) -> str:
    """`standing`, except that a beat whose second offer (`Visit.second_chance_of`) has a standing of its own stands as
    that does: what waits on the first visit's result also holds for the second's. The second never comes while the first
    stands any other way than missed, so it has a standing only after a miss."""
    again = second_of(world, beat)
    later = standing(state, again) if again is not None else "unmet"
    return standing(state, beat) if later == "unmet" else later
