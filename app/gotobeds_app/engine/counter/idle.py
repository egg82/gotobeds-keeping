"""A slot with nothing more in it, and the vignette it closes on (docs/decisions/days.md, "A slot with nothing more in
it closes on a vignette, and the odd one is off"). Chance draws the vignette, never anything else: ending the slot
counts its streams' draws in `State.draws`, nothing more, so a replay says the same thing at the same slot.

Two draws per closing, each a shuffle bag (`chance.py`): stream `idle.off` from `off_one_in` tokens, one of them off,
says whether this is the off one; then `idle.<plain|off>.<season>` picks the vignette from that season's pool of its
kind. Each stream is always drawn with the same items in the same order, so every run of `off_one_in` closings holds
exactly one off vignette and no vignette repeats before its pool has come round.

A closing is the first of these that applies, and only the last draws from the season's bags, so the guarantees above
hold over the vignettes actually said:
- a slot that played a beat naming an `aftermath` line closes on that line;
- a slot that played a `heavy` beat with no `aftermath`, and the next slot of that day, close on a line drawn from the
  `warm` set (stream `idle.warm`); a later day is back to the bags, and a warm line fills an `aftermath`, never replaces it;
- a `once` vignette is said at the first closing from its `from_day` (in its `slot`, if it names one), then never again
  (stream `idle.once.<id>` counts it said);
- a bag vignette with a `from_day` is out of the pool before that day, and a day that holds one back draws from streams
  of its own (`.before<day>`), so a pool that changes by day never breaks a bag."""

from dataclasses import dataclass, replace

from ..chance import draw
from ..content.kinds.idle import Idle, Vignette
from ..day import Slot
from ..endings.after import frozen
from ..passing.empty import is_empty
from .introduce import holds_slot
from .order import slot_beats
from ..slots import spend
from ..state import State
from ..world import World

FRONT_SLOTS = (Slot.MORNING, Slot.AFTERNOON)


@dataclass(frozen=True)
class Closing:
    line: str
    """The line id the slot closes on."""
    vignette: Vignette | None
    """The vignette it came from; None for a beat's `aftermath` line."""
    state: State
    """The state with the draws the closing makes counted."""


def _concluded(state: State, world: World, slot: Slot) -> list[str]:
    """The beats of `slot` on `state.day` concluded, latest first (a lapse, `"none"`, is no beat played)."""
    beats = slot_beats(state, world, state.day, slot)
    behind = set(beats[:state.beat] if slot is state.slot else beats)
    return [b for b, r in reversed(state.results) if b in behind and r != "none"]


def aftermath(state: State, world: World) -> str | None:
    """The `aftermath` line of the latest beat concluded in this slot that names one; None when none did. Any other
    beat's outranks a riding scene's (`days.riding`), whichever came later."""
    lines = world.content.aftermath_by_beat
    if not lines:
        return None
    named = [b for b in _concluded(state, world, state.slot) if b in lines]
    ridden = {r.scene for r in world.content.days.riding}
    placed = [b for b in named if b not in ridden]
    return lines[(placed or named)[0]] if named else None


def _heavy(state: State, world: World) -> bool:
    """This slot, or the one before it on the day, concluded a `heavy` beat."""
    heavy = world.content.heavy_beats
    before = Slot.MORNING if state.slot is Slot.AFTERNOON else None
    return any(b in heavy for slot in (state.slot, before) if slot is not None for b in _concluded(state, world, slot))


def _said(state: State, vignette: Vignette) -> bool:
    return state.drawn(f"idle.once.{vignette.id}") > 0


def _once(state: State, world: World, idle: Idle) -> Vignette | None:
    """The first `once` vignette that may be said now and has not been."""
    return next((v for v in idle.once if not _said(state, v) and state.day >= (v.from_day or 0)
                 and v.slot in (None, state.slot.value)), None)


def _closing(state: State, world: World) -> Closing | None:
    """What a front-room slot that is done closes on, in this order: its beat's `aftermath` line; a warm line, when
    the slot or the one before it on the day played a heavy beat; a `once` vignette; the season's bags. None at night,
    with no idle content (an `aftermath` line still counts), or once an ending is fixed (`endings/after.py`)."""
    idle = world.content.idle
    if state.slot not in FRONT_SLOTS or frozen(state):
        return None
    line = aftermath(state, world)
    if line is not None:
        return Closing(line, None, state)
    if idle is None:
        return None
    if idle.warm and _heavy(state, world):
        vignette, after = draw(state, "idle.warm", idle.warm)
        return Closing(vignette.line, vignette, after)
    once = _once(state, world, idle)
    if once is not None:
        return Closing(once.line, once, replace(state, draws=tuple(sorted((*state.draws, (f"idle.once.{once.id}", 1))))))
    season, held = world.calendar.facts(state.day).season, idle.held(world.calendar.facts(state.day).season, state.day)
    suffix = "" if held is None else f".before{held}"
    off, after = draw(state, "idle.off", (True,) + (False,) * (idle.off_one_in - 1))
    vignette, after = draw(after, f"idle.{'off' if off else 'plain'}.{season}{suffix}", idle.pool(off, season, state.day))
    return Closing(vignette.line, vignette, after)


def slot_done(state: State, world: World) -> bool:
    """The slot holds nothing more: nobody at the counter or still to come to it, and nothing to do that anything open
    is owed (`passing/empty.py`, `is_empty`; making ahead never holds a slot). A guided First's steps are held by its beat
    at the counter and the remedy it owes, so a slot with one pending is never done; nor is one with an introduction step
    pending, but for the step about the slot passing (`introduce.py`, `holds_slot`)."""
    return is_empty(state, world) and not holds_slot(state, world)


def closing(state: State, world: World) -> Vignette | None:
    """The vignette the slot closes on: the next closing, in a front-room slot that is done; None when it has none or
    closes on a beat's `aftermath` line."""
    if not slot_done(state, world):
        return None
    c = _closing(state, world)
    return None if c is None else c.vignette


def closing_line(state: State, world: World) -> str | None:
    """The line id a done front-room slot closes on: its beat's `aftermath` line, else its vignette's; None as
    `closing` says."""
    if not slot_done(state, world):
        return None
    c = _closing(state, world)
    return None if c is None else c.line


def close(state: State, world: World) -> State:
    """`state` with its closing's draws counted (`EndSlot` from a slot with nothing more in it), or unchanged when it has
    none or closes on an `aftermath` line. An introduction step pending does not change it, so no logged `EndSlot` draws
    differently for one."""
    if not is_empty(state, world):
        return state
    c = _closing(state, world)
    return state if c is None else c.state


def wait(state: State, world: World, hours: int) -> State:
    """`Wait(hours)`: spend them, refused as `slots.spend` refuses. Nothing is drawn and the slot does not end."""
    return spend(state, world, hours)
