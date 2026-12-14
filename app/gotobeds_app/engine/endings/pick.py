"""Which ending the save reaches (docs/systems/engine.md, "Endings"; docs/decisions/endings.md, "The patron who trusts you most
picks the ending"; story bible, Story tab, "Endings"). Derived from the save, never stored. From the walk's dawn
(`standing/costs.py`, `walk_day`) the ending is the marsh, whatever the day and whatever any patron's trust; otherwise
it is None before the content's ending day, and from that day the rule picks it, first that applies:

1. The shop: the back room was never opened (no working on `State.workings`).
2. Everyone else is all right: every patron's fate met with remedies and releases alone (`fixed.py`).
3. Spread thin: no patron's way is finished.
4. Otherwise the top patron is the most trusted of those whose way is finished (ties: the way finished first, then
   content order), and the second the most trusted of the other patrons (ties: content order). When the second's trust
   is at least three-quarters of the top's, both are above 0, and the pair has a mixed ending whose row's ways
   (`finished`, `unfinished`) and the results its `when` names stand as it requires, the mix plays; otherwise the top patron's ending plays, with the
   second at the door in the last scene.

The ending is fixed on `State.ending` by the first command that reaches it (`fix`), and play after it is its own
scenes only (`after.py`), so nothing done after it changes the ending shown.

Content keys a scene on the ending through a `when` on `ending` (`ending_state`), naming colourings (`colour.py`), and
on the patron at its door through a `when` on `door` (`door_state`), and on what is true in its world, whichever ending
it is, through a `when` on `fiction` (`fiction_state`)."""

from ..content import Content, EndingType, Endings, When
from ..back_room.wall import ring_state
from ..passing.stood import standing
from ..standing.costs import walk_day
from ..standing.pages import finishing_piece
from ..standing.patrons import trust
from ..state import State, replace
from ..world import World
from .colour import by_cost, by_counter
from .fixed import fixed_everything
from .reached import Reached

UNREACHED = "unreached"
"""Where a `when` on an ending stands while that ending is not the one reached (or none is yet)."""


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
    mix = None if second is None else endings.of_kind("mix", frozenset({top, second}))
    if mix is not None and second is not None and _mix_plays(state, mix, top, second, set(finished)):
        return mix, None
    return endings.of_kind("patron", frozenset({top})), second


def _mix_plays(state: State, mix: EndingType, top: str, second: str, finished: set[str]) -> bool:
    """Both patrons trust the shopkeeper (above 0), the second at least three-quarters as much as the top, the ways the
    mix's row requires finished, or unfinished, are, and the results and rings its row's `when` names stand so."""
    t, s = trust(state, top), trust(state, second)
    stands = mix.when is None or all(
        standing(state, c.beat) in c.states if c.beat is not None else ring_state(state, c.ring or "") in c.states
        for c in mix.when.conditions)
    return (t > 0 and s > 0 and 4 * s >= 3 * t and set(mix.finished) <= finished
            and not set(mix.unfinished) & finished and stands)


def _pick(state: State, world: World, endings: Endings) -> tuple[EndingType | None, str | None]:
    if not state.workings:
        return endings.of_kind("shop"), None
    if fixed_everything(state, world):
        return endings.of_kind("everyone_else"), None
    return _by_trust(state, world, endings)


def walked(state: State, world: World) -> EndingType | None:
    """The marsh ending, once the walk's dawn has come; None before, or with no marsh ending in content."""
    endings, day = world.content.endings, walk_day(state, world)
    return None if endings is None or day is None or state.day < day else endings.of_kind("marsh")


def ending(state: State, world: World) -> Reached | None:
    """The ending reached: fixed on `State.ending` once it is (`fix`); otherwise the marsh from the walk's dawn, or from
    the content's ending day on what the rule picks now. None before that day, with no endings content, or when content
    lists no ending for what the rule picks (never a guess)."""
    if state.ending is not None:
        return state.ending
    endings = world.content.endings
    marsh = walked(state, world)
    if marsh is not None:
        chosen, door = marsh, None
    elif endings is None or state.day < endings.day:
        return None
    else:
        chosen, door = _pick(state, world, endings)
    if chosen is None:
        return None
    colouring = by_counter(state, world) if chosen.kind == "shop" else by_cost(state)
    return Reached(chosen.id, chosen.kind, colouring, door)


def _return_waiting(state: State, world: World) -> bool:
    """A return scene queued on `State.next_up` still has its remedy set aside, so it plays before anything is fixed."""
    returning = world.content.returning
    return any(b in returning and any(o.visit == returning[b] and o.set_aside for o in state.ledger) for b in state.next_up)


def fix(state: State, world: World) -> State:
    """`state` with the ending fixed on `State.ending` the first time one is reached, so nothing done after the ending
    day changes what was shown; unchanged otherwise, and while a return queued for the morning it is reached on has yet
    to play (its hand-over writes the save, so the ending is picked from the save after it). Run after every command
    (`play.py`)."""
    if state.ending is not None or _return_waiting(state, world):
        return state
    reached = ending(state, world)
    return state if reached is None else replace(state, ending=reached)


def ending_state(state: State, world: World, ending_id: str) -> str:
    """Where a `when` on ending `ending_id` stands: the colouring when it is the ending reached, else `UNREACHED`."""
    reached = ending(state, world)
    return reached.colouring if reached is not None and reached.id == ending_id else UNREACHED


NO_DOOR = "none"
"""Where a `when` on an ending's door stands when that ending is reached with nobody at the door (a mix, or a kind with no
patrons)."""


def door_state(state: State, world: World, ending_id: str) -> str:
    """Where a `when` on the door of ending `ending_id` stands: the patron at the door when it is the ending reached (or
    `NO_DOOR`), else `UNREACHED`."""
    reached = ending(state, world)
    if reached is None or reached.id != ending_id:
        return UNREACHED
    return reached.door or NO_DOOR


def fiction_state(state: State, world: World, fiction: str) -> str:
    """Where a `when` on `fiction` stands: the colouring of the ending reached when its content carries `fiction`, else
    `UNREACHED`."""
    reached = ending(state, world)
    return reached.colouring if reached is not None and _carries(world.content, reached.id, fiction) else UNREACHED


def _carries(content: Content, ending_id: str, fiction: str) -> bool:
    endings = content.endings
    return endings is not None and any(e.id == ending_id and fiction in e.fiction for e in endings.endings)


def names_ending(content: Content, c: When, ending_id: str) -> bool:
    """Condition `c` (one with `on_ending`) is about ending `ending_id`: it names it by `ending` or `door`, or names a
    fiction that ending's content carries."""
    return _carries(content, ending_id, c.fiction) if c.fiction is not None else ending_id in (c.ending, c.door)
