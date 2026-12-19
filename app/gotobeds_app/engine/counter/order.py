"""The order beats come to the counter in (docs/systems/engine.md, "Day and slots"; docs/decisions/days.md, "Every played day
is worth playing"): the beats a played day places in each slot come to the counter one at a time, in data order.

The beats of a slot are `PlayedDay.beats[slot]` for the played day whose `day` is the state's day, followed by the
ordinary customers its `customers` brings (`customers.py`); a day that is not played has no beats in any slot. A morning the shopkeeper sleeps through (`State.asleep`) has none: its beats come
back later, ahead of the afternoon's own. `State.beat` counts the current slot's beats behind the player and is 0 on entering
any slot. The beat at the counter is the first not behind whose scene `when` holds now (`passing/beat_state.py`; one
that does not is passed over, records nothing, and may come later in the slot if it then holds); once none is left,
the counter is empty. A slot the calendar
closes keeps its beats: they come to the counter as in any slot, but nothing there may spend hours.

A beat at the counter stays there until it goes (docs/decisions/counter.md, "A beat at the counter stays until it
goes"). When a command that lets nothing go makes a beat passed over earlier in the slot come while another is at the
counter, the one at the counter stays, and the beats the command made come follow it, ahead of the slot's beats still to
come: `State.next_up` holds them, in that order, and comes first. A beat goes behind the player with everything ahead of
it in that order, so the ones passed over that still do not come stay behind; the ones the command that let it go
brought (a hand-over that ends the scene waiting for it, `hand_over.py`, can do both) come next, through `next_up`."""

from ..day import Slot
from ..endings.after import beats_on
from ..marsh.assessor import own_scene, riders
from ..marsh.figure import at_dawn, at_step
from ..passing.beat_state import comes
from ..passing.kept import Kept
from ..state import State, replace
from ..world import World
from .customers import coming, holding
from .lapsing.stays_away import barred
from .terms import asking
from .riding import rides
from .waiting import waiting


def placed(world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The beats content places in `slot` on `day`."""
    played = world.content.played_by_day.get(day)
    return () if played is None else played.beats[slot]


def _own(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The placed beats, then the visits still waiting from an earlier day (`waiting.py`), then the ordinary customers Chance brings to the slot (`customers.py`), then in the afternoon
    the Assessor's scene of a day no played morning carries (`marsh/assessor.py`, `own_scene`)."""
    own = own_scene(state, world, day) if slot is Slot.AFTERNOON else ()
    return placed(world, day, slot) + waiting(state, world, day, slot) + coming(world, state.seed, day, slot, holding(state, world), barred(state, world)) + own


def _with_riders(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The slot's own beats; on the morning Ebba arrives at the back step, her line there ahead of them; on a played day's
    morning after, that line riding along after them; on a played day's morning that is not quiet, the Assessor's scenes
    and then the riding scenes, Ebba's reports among them, riding along after those (`marsh/figure.py`,
    `marsh/assessor.py`, `counter/riding.py`)."""
    here = _own(state, world, day, slot)
    if slot is not Slot.MORNING:
        return here
    morning = at_dawn(state, world, day) + here + at_step(state, world, day)
    played = world.content.played_by_day.get(day)
    if played is None or played.quiet:
        return morning
    return morning + riders(state, world, day) + rides(state, world, day)


def slot_beats(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The beats that come in `slot` on `day`, in order: none in a morning slept through, whose beats come ahead of the
    afternoon's own; on a played day's morning, the Assessor's scenes ride along after its placed beats. Around an ending,
    what of them comes is `endings/after.py`'s. Kept per state and slot (`passing/kept.py`): reading how far a way
    still reaches asks the same state's slots many times over."""
    kept = _beats_kept.of(state, world)
    if (day, slot) not in kept:
        kept[day, slot] = _slot_beats(state, world, day, slot)
    return kept[day, slot]


_beats_kept = Kept[tuple[int, Slot], tuple[str, ...]]()


def _slot_beats(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    if state.asleep(day, slot):
        return ()
    if slot is Slot.AFTERNOON and state.asleep(day, Slot.MORNING):
        return (beats_on(state, world, day, Slot.MORNING, _with_riders(state, world, day, Slot.MORNING))
                + beats_on(state, world, day, slot, _own(state, world, day, slot)))
    return beats_on(state, world, day, slot, _with_riders(state, world, day, slot))


_showing_kept = Kept[None, tuple[int, str] | None]()


def showing(state: State, world: World) -> tuple[int, str] | None:
    """The beat at the counter and where it stands: the first of `State.next_up` whose `when` holds now, at its index
    counted back from the end of `next_up` (below 0), or else the first of the slot's beats not behind the player whose
    `when` holds, at its index in the slot. Kept per state (`passing/kept.py`): a player asks the same state's counter
    many times over."""
    kept = _showing_kept.of(state, world)
    if None in kept:
        return kept[None]
    queue = state.next_up
    at = next(((k - len(queue), b) for k, b in enumerate(queue) if _stays(state, world, b)), None)
    if at is not None and at[1] in world.content.returning:
        at = _echo_first(state, world) or at
    if at is None:
        beats = slot_beats(state, world, state.day, state.slot)
        at = next(((i, beats[i]) for i in range(state.beat, len(beats)) if comes(state, world, beats[i])), None)
    kept[None] = at
    return at


def _echo_first(state: State, world: World) -> tuple[int, str] | None:
    """On an echo-pair morning, the first echo scene of the slot's beats still ahead that comes now, at its index in the
    slot: it plays ahead of a return scene waiting in `next_up` (docs/decisions/counter.md, "A promised remedy is set aside, and collected")."""
    played = world.content.played_by_day.get(state.day)
    if played is None or not played.echo_pair:
        return None
    beats = slot_beats(state, world, state.day, state.slot)
    return next(((i, beats[i]) for i in range(state.beat, len(beats))
                 if (scene := world.content.scene_by_id.get(beats[i])) is not None and scene.echo and comes(state, world, beats[i])), None)


def _stays(state: State, world: World, beat: str) -> bool:
    """`beat`, held in `next_up`, still comes: its `when` holds, or its price is still being asked (it was at the counter
    when the pick that owes the work made its own `when` fail)."""
    return comes(state, world, beat) or asking(state, beat) is not None


def counter(state: State, world: World) -> str | None:
    """The id of the beat at the counter (a visit or scene id), or None when the slot's beats are all behind or none
    still ahead comes now (a scene whose `when` does not hold is passed over, `passing/beat_state.py`)."""
    at = showing(state, world)
    return None if at is None else at[1]


def gone(after: State, world: World, at: tuple[int, str]) -> State:
    """`after` with the beat `showing` found at `at` behind the player, and everything ahead of it with it; the return
    scenes waiting in `next_up` stay when an echo played ahead of them (`_echo_first`)."""
    if at[0] < 0:
        return replace(after, next_up=after.next_up[len(after.next_up) + at[0] + 1:])
    return replace(after, beat=at[0] + 1, next_up=tuple(b for b in after.next_up if b in world.content.returning))


def behind(after: State, state: State, world: World) -> State:
    """`after` with the beat at the counter in `state` behind the player; `after` itself when the counter was empty."""
    at = showing(state, world)
    return after if at is None else gone(after, world, at)


def hold(before: State, after: State, world: World) -> State:
    """`after`, the state a command reached from `before`, with the beat at the counter in `before` still there when the
    command let nothing go and yet another beat, passed over ahead of it, came to the counter in its place; when the
    command let it go, with the beats it brought from among those passed over ahead of it coming next."""
    was = showing(before, world)
    if was is None or (after.day, after.slot) != (before.day, before.slot):
        return after
    if (after.beat, after.next_up) != (before.beat, before.next_up):
        return _brought_on(before, after, world, was)
    now = showing(after, world)
    if now is None or now == was or not _stays(after, world, was[1]):
        return after
    queue = after.next_up
    if was[0] < 0:
        k = len(queue) + was[0]
        return replace(after, next_up=(was[1], *(b for b in queue[:k] if comes(after, world, b)), *queue[k + 1:]))
    beats = slot_beats(after, world, after.day, after.slot)
    if was[0] >= len(beats) or beats[was[0]] != was[1]:
        return after
    passed = (*queue, *beats[after.beat:was[0]])
    return replace(after, beat=was[0] + 1, next_up=(was[1], *(b for b in passed if comes(after, world, b))))


def _passed_ahead(before: State, world: World, was: tuple[int, str]) -> tuple[str, ...]:
    """The beats `showing` passed over in `before` to reach `was`: none of them came then."""
    if was[0] < 0:
        return before.next_up[:len(before.next_up) + was[0]]
    return (*before.next_up, *slot_beats(before, world, before.day, before.slot)[before.beat:was[0]])


def _brought_on(before: State, after: State, world: World, was: tuple[int, str]) -> State:
    """`after`, in which a beat went, with the beats passed over ahead of `was` that come now and went behind the player
    with it first in `next_up`."""
    passed = _passed_ahead(before, world, was)
    if not passed:
        return after
    ahead = (*after.next_up, *slot_beats(after, world, after.day, after.slot)[after.beat:])
    lost = tuple(b for b in passed if b not in ahead and comes(after, world, b))
    waiting = next((i for i, b in enumerate(after.next_up) if b not in world.content.returning), len(after.next_up))
    return replace(after, next_up=(*after.next_up[:waiting], *lost, *after.next_up[waiting:])) if lost else after
