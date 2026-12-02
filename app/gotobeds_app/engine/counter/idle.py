"""Waiting in the front room: an hour by the fire or at the window, and the vignette it brings (docs/decisions.md,
"Waiting is a vignette, and the odd one is off"). Chance draws it, never anything else: a wait spends its hours and
advances its streams' counts in `State.draws`, nothing more, so a replay says the same thing at the same wait.

Two draws per wait, each a shuffle bag (`chance.py`): stream `idle.off` from `off_one_in` tokens, one of them off,
says whether this is the off one; then `idle.<plain|off>.<season>` picks the vignette from that season's pool of its
kind. Each stream is always drawn with the same items in the same order, so every run of `off_one_in` waits holds
exactly one off vignette and no vignette repeats before its pool has come round."""

from dataclasses import dataclass

from ..chance import draw
from ..content.kinds.idle import Vignette
from ..day import Slot
from ..end_slot import EndSlotPreview, preview_end_slot, run_end_slot
from ..slots import is_shut, spend
from ..state import State
from ..world import World
from .visits import counter
from ..endings.after import frozen

FRONT_SLOTS = (Slot.MORNING, Slot.AFTERNOON)
IDLE_HOURS = 1
"""The hours a wait offered at the counter spends."""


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


def vignette(state: State, world: World) -> Vignette | None:
    """What the next wait from `state` says; None with no idle content or outside the front room's slots."""
    drawn = _draw(state, world)
    return None if drawn is None else drawn.vignette


def _last(state: State, world: World, spent: State) -> bool:
    """`spent` is `state` after the front-room wait on offer (`idles`) took the slot's last hours."""
    return spent.hours_left == 0 and idles(state, world) is not None


def wait(state: State, world: World, hours: int) -> State:
    """`Wait(hours)`: spend them (refused as `slots.spend` refuses), then count the vignette's draws. Spending the front
    room's last hours, when a wait is on offer (`idles`), ends the slot as `EndSlot()` does, from the state with the draws
    counted."""
    spent = spend(state, world, hours)
    drawn = _draw(spent, world)
    after = spent if drawn is None else drawn.state
    return run_end_slot(after, world)[1] if _last(state, world, spent) else after


def sit_end(state: State, world: World, hours: int) -> EndSlotPreview | None:
    """What ending the slot lets go when `Wait(hours)` spends its last hours, the same preview `EndSlot()` gives from the
    state after them; None when the wait leaves hours or is no front-room wait. Refused as `wait` is."""
    spent = spend(state, world, hours)
    return preview_end_slot(spent, world) if _last(state, world, spent) else None


@dataclass(frozen=True)
class Sit:
    """The wait offered now, to sit in the front room."""
    hours: int
    ends_slot: bool
    """Its hours are all the slot has left: sitting them leaves the slot none, so ending it is all that takes time."""


def idles(state: State, world: World) -> Sit | None:
    """The wait of `IDLE_HOURS` offered now: in a front-room slot that is open with that many hours left, nobody at the
    counter, and something for it to say; None otherwise."""
    if frozen(state):
        return None
    offered = (world.content.idle is not None and state.slot in FRONT_SLOTS and not is_shut(state, world, state.day, state.slot)
               and state.hours_left >= IDLE_HOURS and counter(state, world) is None)
    return Sit(IDLE_HOURS, state.hours_left == IDLE_HOURS) if offered else None
