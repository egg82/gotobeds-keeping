"""Which ending the save reaches (docs/systems.md, "Endings"; docs/decisions.md, "The patron who trusts you most picks
the ending"; story bible, Story tab, "Endings"). Derived from the save, never stored, and None before the content's
ending day. The rule, first that applies:

1. The shop: the back room was never opened (no working on `State.workings`).
2. Everyone else is all right: every real problem fixed with remedies and releases alone (`fixed.py`).
3. Spread thin: no patron's way is finished.
4. Otherwise the top patron is the most trusted of those whose way is finished (ties: the way finished first, then
   content order), and the second the most trusted of the other patrons (ties: content order). When the second's trust
   is at least three-quarters of the top's and the pair has a mixed ending, the mix plays; otherwise the top patron's
   ending plays, with the second at the door in the last scene.

Content keys a scene on the ending through a `when` on `ending` (`ending_state`), naming colourings (`colour.py`)."""

from dataclasses import dataclass

from ..content import EndingType, Endings
from ..standing.pages import finishing_piece, progress
from ..standing.patrons import trust
from ..state import State
from ..world import World
from .colour import by_cost, by_counter
from .fixed import fixed_everything

UNREACHED = "unreached"
"""Where a `when` on an ending stands while that ending is not the one reached (or none is yet)."""


@dataclass(frozen=True)
class Reached:
    id: str
    kind: str
    colouring: str
    door: str | None = None
    """The second patron, at the door in the last scene of a single patron's ending; None for any other."""
    started: tuple[str, ...] = ()
    """The patrons with a piece of their way written, in content order: Spread thin's last week visits each."""


def _patrons(world: World) -> tuple[str, ...]:
    return tuple(v.id for v in world.content.villagers if v.role == "patron")


def _finished_on(state: State, world: World, patron: str) -> int | None:
    """The day `patron`'s way was finished, or None."""
    end = finishing_piece(world, patron)
    return None if end is None else next((day for x, day in state.learned if x == end.id), None)


def _by_trust(state: State, world: World, endings: Endings) -> tuple[EndingType | None, str | None]:
    patrons = _patrons(world)
    finished = {p: day for p in patrons if (day := _finished_on(state, world, p)) is not None}
    if not finished:
        return endings.of_kind("spread_thin"), None
    top = min(finished, key=lambda p: (-trust(state, p), finished[p], patrons.index(p)))
    second = min((p for p in patrons if p != top), key=lambda p: (-trust(state, p), patrons.index(p)), default=None)
    if second is not None and 4 * trust(state, second) >= 3 * trust(state, top):
        mix = endings.of_kind("mix", frozenset({top, second}))
        if mix is not None:
            return mix, None
    return endings.of_kind("patron", frozenset({top})), second


def _pick(state: State, world: World, endings: Endings) -> tuple[EndingType | None, str | None]:
    if not state.workings:
        return endings.of_kind("shop"), None
    if fixed_everything(state, world):
        return endings.of_kind("everyone_else"), None
    return _by_trust(state, world, endings)


def ending(state: State, world: World) -> Reached | None:
    """The ending reached, from the content's ending day on; None before it, with no endings content, or when content
    lists no ending for what the rule picks (never a guess)."""
    endings = world.content.endings
    if endings is None or state.day < endings.day:
        return None
    chosen, door = _pick(state, world, endings)
    if chosen is None:
        return None
    colouring = by_counter(state, world) if chosen.kind == "shop" else by_cost(state)
    started = tuple(p for p in _patrons(world) if progress(state, world, p)[0] > 0)
    return Reached(chosen.id, chosen.kind, colouring, door, started)


def ending_state(state: State, world: World, ending_id: str) -> str:
    """Where a `when` on ending `ending_id` stands: the colouring when it is the ending reached, else `UNREACHED`."""
    reached = ending(state, world)
    return reached.colouring if reached is not None and reached.id == ending_id else UNREACHED
