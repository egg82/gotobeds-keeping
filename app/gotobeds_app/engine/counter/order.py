"""The order beats come to the counter in (docs/systems.md, "Day and slots"; docs/decisions.md, "Every played day is
worth playing"): the beats a played day places in each slot come to the counter one at a time, in data order.

The beats of a slot are `PlayedDay.beats[slot]` for the played day whose `day` is the state's day; a day that is not
played has no beats in any slot. A morning the shopkeeper sleeps through (`State.asleep`) has none: its beats come
back later, ahead of the afternoon's own. `State.beat` counts the current slot's beats behind the player and is 0 on entering
any slot. The beat at the counter is the first not behind whose scene `when` holds now (`passing/beat_state.py`; one
that does not is passed over, records nothing, and may come later in the slot if it then holds); once none is left,
the counter is empty. A slot the calendar
closes keeps its beats: they come to the counter as in any slot, but nothing there may spend hours."""

from ..day import Slot
from ..endings.after import beats_on
from ..marsh.assessor import riders
from ..marsh.figure import at_dawn
from ..passing.beat_state import comes
from ..state import State
from ..world import World
from .riding import riding


def placed(world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The beats content places in `slot` on `day`."""
    for played in world.content.days.played:
        if played.day == day:
            return played.beats[slot]
    return ()


def _with_riders(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The placed beats; on any morning, Ebba at the back step ahead of them; on a played day's morning, the Assessor's
    scenes and then the riding scenes, Ebba's reports among them, riding along after them (`marsh/assessor.py`,
    `counter/riding.py`)."""
    here = placed(world, day, slot)
    if slot is not Slot.MORNING:
        return here
    dawn = at_dawn(state, world, day)
    if not any(d.day == day for d in world.content.days.played):
        return dawn + here
    rides = tuple(s for s, theirs in riding(world, day) if theirs is None or any(comes(state, world, b) for b in theirs))
    return dawn + here + riders(state, world, day) + rides


def slot_beats(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The beats that come in `slot` on `day`, in order: none in a morning slept through, whose beats come ahead of the
    afternoon's own; on a played day's morning, the Assessor's scenes ride along after its placed beats. Around an ending,
    what of them comes is `endings/after.py`'s."""
    if state.asleep(day, slot):
        return ()
    if slot is Slot.AFTERNOON and state.asleep(day, Slot.MORNING):
        return (beats_on(state, world, day, Slot.MORNING, _with_riders(state, world, day, Slot.MORNING))
                + beats_on(state, world, day, slot, placed(world, day, slot)))
    return beats_on(state, world, day, slot, _with_riders(state, world, day, slot))


_last_showing: list[tuple[State, World, tuple[int, str] | None]] = []


def showing(state: State, world: World) -> tuple[int, str] | None:
    """The beat at the counter and its index in the slot: the first not behind the player whose `when` holds now. Kept
    for the state asked about last: a player asks the same state's counter many times over."""
    if _last_showing and _last_showing[0][0] is state and _last_showing[0][1] is world:
        return _last_showing[0][2]
    beats = slot_beats(state, world, state.day, state.slot)
    at = next(((i, beats[i]) for i in range(state.beat, len(beats)) if comes(state, world, beats[i])), None)
    _last_showing[:] = [(state, world, at)]
    return at


def counter(state: State, world: World) -> str | None:
    """The id of the beat at the counter (a visit or scene id), or None when the slot's beats are all behind or none
    still ahead comes now (a scene whose `when` does not hold is passed over, `passing/beat_state.py`)."""
    at = showing(state, world)
    return None if at is None else at[1]


def behind(state: State, world: World) -> int:
    """`State.beat` once the beat at the counter is behind the player."""
    at = showing(state, world)
    return state.beat if at is None else at[0] + 1
