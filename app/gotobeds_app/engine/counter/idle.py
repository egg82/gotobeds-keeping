"""A slot with nothing more in it, and the vignette it closes on (docs/decisions/days.md, "A slot with nothing more in
it closes on a vignette, and the odd one is off"). Chance draws the vignette, never anything else: ending the slot
counts its streams' draws in `State.draws`, nothing more, so a replay says the same thing at the same slot.

Two draws per closing, each a shuffle bag (`chance.py`): stream `idle.off` from `off_one_in` tokens, one of them off,
says whether this is the off one; then `idle.<plain|off>.<season>` picks the vignette from that season's pool of its
kind. Each stream is always drawn with the same items in the same order, so every run of `off_one_in` closings holds
exactly one off vignette and no vignette repeats before its pool has come round.

A slot that played a beat naming an `aftermath` line closes on that line instead, and nothing is drawn for it: the bags
carry on at the next closing, so the guarantees above hold over the vignettes actually said. So does a closing, a
vignette with a `when` on `years` (`standing/years_line.py`): it is outside the bags, and the slot takes the first whose
`when` holds, unsaid, after the visit of its `after` villager when it names one."""

from dataclasses import dataclass

from ..chance import draw
from ..content.kinds.idle import Vignette
from ..day import Slot
from ..endings.after import frozen
from ..passing.beat_state import holds
from ..passing.empty import is_empty
from ..standing.years_line import note_shown
from .said import was_said
from .introduce import holds_slot
from .order import slot_beats
from ..slots import spend
from ..state import State
from ..world import World

FRONT_SLOTS = (Slot.MORNING, Slot.AFTERNOON)


@dataclass(frozen=True)
class Drawn:
    vignette: Vignette
    state: State
    """The state with both draws counted."""


def _played(state: State, world: World) -> set[str]:
    """The villagers whose visits were concluded in this slot."""
    visits = world.content.visit_by_id
    behind = slot_beats(state, world, state.day, state.slot)[:state.beat]
    return {visits[b].villager for b in behind if b in visits}


def _closing(state: State, world: World) -> Vignette | None:
    """The first closing of the content whose `when` holds, that has not been said, and whose villager was played in this
    slot; the slot closes on it and nothing is drawn."""
    idle = world.content.idle
    if idle is None or not idle.closings:
        return None
    played = _played(state, world)
    return next((v for v in idle.closings if not was_said(state, v.line) and (v.after is None or v.after in played)
                 and holds(state, world, v.when)), None)


def _draw(state: State, world: World) -> Drawn | None:
    idle = world.content.idle
    if idle is None or state.slot not in FRONT_SLOTS:
        return None
    grey = _closing(state, world)
    if grey is not None:
        return Drawn(grey, state)
    season = world.calendar.facts(state.day).season
    off, after = draw(state, "idle.off", (True,) + (False,) * (idle.off_one_in - 1))
    vignette, after = draw(after, f"idle.{'off' if off else 'plain'}.{season}", idle.pool(off, season))
    return Drawn(vignette, after)


def aftermath(state: State, world: World) -> str | None:
    """The `aftermath` line of the latest beat concluded in this slot that names one; None when none did. Any other
    beat's outranks a riding scene's (`days.riding`), whichever came later. Every beat concluded in the slot is among its
    beats behind the player (`order.py`), and a lapse (`"none"`) is no beat played."""
    lines = world.content.aftermath_by_beat
    if not lines:
        return None
    behind = set(slot_beats(state, world, state.day, state.slot)[:state.beat])
    named = [b for b, r in reversed(state.results) if b in behind and b in lines and r != "none"]
    ridden = {r.scene for r in world.content.days.riding}
    placed = [b for b in named if b not in ridden]
    return lines[(placed or named)[0]] if named else None


def slot_done(state: State, world: World) -> bool:
    """The slot holds nothing more: nobody at the counter or still to come to it, and nothing to do that anything open
    is owed (`passing/empty.py`, `is_empty`; making ahead never holds a slot). A guided First's steps are held by its beat
    at the counter and the remedy it owes, so a slot with one pending is never done; nor is one with an introduction step
    pending, but for the step about the slot passing (`introduce.py`, `holds_slot`)."""
    return is_empty(state, world) and not holds_slot(state, world)


def closing(state: State, world: World) -> Vignette | None:
    """The vignette the slot closes on: the next draw, in a front-room slot that is done; None otherwise, at night, with
    no idle content, once an ending is fixed (nothing but the time moves then, `endings/after.py`), or when the slot
    closes on a beat's `aftermath` line instead."""
    if frozen(state) or not slot_done(state, world) or aftermath(state, world) is not None:
        return None
    drawn = _draw(state, world)
    return None if drawn is None else drawn.vignette


def closing_line(state: State, world: World) -> str | None:
    """The line id a done front-room slot closes on: its beat's `aftermath` line, else its vignette's; None as
    `closing` says."""
    if state.slot not in FRONT_SLOTS or frozen(state) or not slot_done(state, world):
        return None
    line = aftermath(state, world)
    if line is not None:
        return line
    vignette = closing(state, world)
    return None if vignette is None else vignette.line


def close(state: State, world: World) -> State:
    """`state` with its closing vignette's draws counted (`EndSlot` from a slot with nothing more in it), or unchanged
    when it has none or closes on an `aftermath` line. An introduction step pending does not change it, so no logged
    `EndSlot` draws differently for one."""
    drawn = (_draw(state, world) if not frozen(state) and is_empty(state, world) and aftermath(state, world) is None
             else None)
    if drawn is None:
        return state
    return note_shown(drawn.state, drawn.vignette.line) if drawn.vignette.when is not None else drawn.state


def wait(state: State, world: World, hours: int) -> State:
    """`Wait(hours)`: spend them, refused as `slots.spend` refuses. Nothing is drawn and the slot does not end."""
    return spend(state, world, hours)
