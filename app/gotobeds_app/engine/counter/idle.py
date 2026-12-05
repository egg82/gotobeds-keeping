"""A slot with nothing more in it, and the vignette it closes on (docs/decisions/days.md, "A slot with nothing more in
it closes on a vignette, and the odd one is off"). Chance draws the vignette, never anything else: ending the slot
counts its streams' draws in `State.draws`, nothing more, so a replay says the same thing at the same slot.

Two draws per closing, each a shuffle bag (`chance.py`): stream `idle.off` from `off_one_in` tokens, one of them off,
says whether this is the off one; then `idle.<plain|off>.<season>` picks the vignette from that season's pool of its
kind. Each stream is always drawn with the same items in the same order, so every run of `off_one_in` closings holds
exactly one off vignette and no vignette repeats before its pool has come round."""

from dataclasses import dataclass

from ..chance import draw
from ..content.kinds.idle import Vignette
from ..day import Slot
from ..endings.after import frozen
from ..passing.empty import is_empty
from .introduce import holds_slot
from ..slots import spend
from ..state import State
from ..world import World

FRONT_SLOTS = (Slot.MORNING, Slot.AFTERNOON)


@dataclass(frozen=True)
class Drawn:
    vignette: Vignette
    state: State
    """The state with both draws counted."""


def _draw(state: State, world: World) -> Drawn | None:
    idle = world.content.idle
    if idle is None or state.slot not in FRONT_SLOTS:
        return None
    season = world.calendar.facts(state.day).season
    off, after = draw(state, "idle.off", (True,) + (False,) * (idle.off_one_in - 1))
    vignette, after = draw(after, f"idle.{'off' if off else 'plain'}.{season}", idle.pool(off, season))
    return Drawn(vignette, after)


def slot_done(state: State, world: World) -> bool:
    """The slot holds nothing more: nobody at the counter or still to come to it, and nothing to do that anything open
    is owed (`passing/empty.py`, `is_empty`; making ahead never holds a slot). A guided First's steps are held by its beat
    at the counter and the remedy it owes, so a slot with one pending is never done; nor is one with an introduction step
    pending, but for the step about the slot passing (`introduce.py`, `holds_slot`)."""
    return is_empty(state, world) and not holds_slot(state, world)


def closing(state: State, world: World) -> Vignette | None:
    """The vignette the slot closes on: the next draw, in a front-room slot that is done; None otherwise, at night, with
    no idle content, or once an ending is fixed (nothing but the time moves then, `endings/after.py`)."""
    if frozen(state) or not slot_done(state, world):
        return None
    drawn = _draw(state, world)
    return None if drawn is None else drawn.vignette


def close(state: State, world: World) -> State:
    """`state` with its closing vignette's draws counted (`EndSlot` from a slot with nothing more in it), or unchanged
    when it has none. An introduction step pending does not change it, so no logged `EndSlot` draws differently for one."""
    drawn = _draw(state, world) if not frozen(state) and is_empty(state, world) else None
    return state if drawn is None else drawn.state


def wait(state: State, world: World, hours: int) -> State:
    """`Wait(hours)`: spend them, refused as `slots.spend` refuses. Nothing is drawn and the slot does not end."""
    return spend(state, world, hours)
