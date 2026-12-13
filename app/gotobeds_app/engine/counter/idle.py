"""A slot with nothing more in it, and the vignette it closes on (docs/decisions/days.md, "A slot with nothing more in
it closes on a vignette, and the odd one is off"). Chance draws the vignette, never anything else: ending the slot
counts its streams' draws in `State.draws`, nothing more, so a replay says the same thing at the same slot.

Two draws per closing: stream `idle.off`, a shuffle bag (`chance.py`) of `off_one_in` tokens, one of them off, says
whether this is the off one; then `idle.<plain|off>.<season>` picks the vignette from the day's pool of its kind. The pick
is the year's bag: every vignette the bags say is written to `State.said` (`said.py`), and the pick is made among the
pool's vignettes not yet said, the season's own before any that name no season, so none is said twice in a year until
every one the day's pool holds has been; then the whole pool. An off vignette is said once a save: an off draw whose pool holds only ones already said closes on a plain
vignette instead, so once all are said every closing is plain.

A closing is the first of these that applies, and only the last draws from the season's bags, so the guarantees above
hold over the vignettes actually said:
- a slot that played a beat naming an `aftermath` line closes on that line;
- each `heavy` beat is owed one line from the `warm` set (stream `idle.warm`) at the first closing that is not an
  `aftermath` line: its own slot's, else the next that day, else the first closing of the next played day, else it is
  dropped (`warm.py`); two warm lines never close in a row, and an `aftermath` is filled, never replaced;
- a closing, a vignette with a `when` on `years` (`standing/years_line.py`), outside the bags: the first whose `when` holds,
  unsaid, after the visit of its `after` villager when it names one (written to `State.said`, `said.py`);
- a `once` vignette is said at the first closing from its `from_day` (in its `slot`, if it names one), then never again
  (written to `State.said`, `said.py`);
- a bag vignette with a `from_day` is out of the pool before that day."""

from dataclasses import dataclass

from ..chance import draw
from ..content.kinds.idle import Idle, Vignette
from ..day import Slot
from ..endings.after import frozen
from ..passing.beat_state import holds
from ..passing.empty import is_empty
from ..standing.blank_list import list_names, releasing_wrote
from .introduce import holds_slot
from . import warm
from .order import slot_beats
from .said import note_said, was_said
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


def _played(state: State, world: World) -> set[str]:
    """The villagers whose visits were concluded in this slot."""
    visits = world.content.visit_by_id
    behind = slot_beats(state, world, state.day, state.slot)[:state.beat]
    return {visits[b].villager for b in behind if b in visits}


def _years(state: State, world: World, idle: Idle) -> Vignette | None:
    """The first closing whose `when` holds, that has not been said, and whose villager was played in this slot."""
    if not idle.closings:
        return None
    played = _played(state, world)
    return next((v for v in idle.closings if not was_said(state, v.line) and (v.after is None or v.after in played)
                 and holds(state, world, v.when) and _written(state, world, v)), None)


def _written(state: State, world: World, v: Vignette) -> bool:
    """A list closing's name is written and was not written by a releasing, which says its own line."""
    if v.names is None:
        return True
    written = list_names(state, world)
    return len(written) >= v.names and not releasing_wrote(world, written[v.names - 1])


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


def _once(state: State, world: World, idle: Idle) -> Vignette | None:
    """The first `once` vignette that may be said now and has not been."""
    calm = not _heavy(state, world)
    return next((v for v in idle.once if not was_said(state, v.line) and state.day >= (v.from_day or 0)
                 and v.slot in (None, state.slot.value) and (calm or not v.calm)), None)


def _closing(state: State, world: World) -> Closing | None:
    """What a front-room slot that is done closes on, in this order: its beat's `aftermath` line; the warm line a heavy
    beat is owed (`warm.py`); a closing on the years spent; a `once` vignette; the season's bags. None at night,
    with no idle content (an `aftermath` line still counts), or once an ending is fixed (`endings/after.py`)."""
    idle = world.content.idle
    if state.slot not in FRONT_SLOTS or frozen(state):
        return None
    due, state = warm.owed(state, world, _heavy(state, world)) if idle is not None and idle.warm else (False, state)
    line = aftermath(state, world)
    if line is not None:
        return Closing(line, None, state)
    if idle is None:
        return None
    if due:
        vignette, after = draw(state, "idle.warm", idle.warm)
        return Closing(vignette.line, vignette, warm.paid(after, world))
    grey = _years(state, world, idle)
    if grey is not None:
        return Closing(grey.line, grey, note_said(state, grey.id, grey.line))
    once = _once(state, world, idle)
    if once is not None:
        return Closing(once.line, once, note_said(state, once.id, once.line))
    off, after = draw(state, "idle.off", (True,) + (False,) * (idle.off_one_in - 1))
    vignette, after = _bagged(after, world, idle, off)
    if off and was_said(after, vignette.line):
        vignette, after = _bagged(after, world, idle, False)
    return Closing(vignette.line, vignette, note_said(after, vignette.id, vignette.line))


def _bagged(state: State, world: World, idle: Idle, off: bool) -> tuple[Vignette, State]:
    """The next vignette of that kind from the day's pool: one not yet said, while the pool holds one, and the season's own
    before any season-less one."""
    season = world.calendar.facts(state.day).season
    pool = idle.pool(off, season, state.day)
    said = {line for _, line, _ in state.said}
    fresh = tuple(v for v in pool if v.line not in said)
    own = tuple(v for v in fresh if v.season is not None)
    return draw(state, f"idle.{'off' if off else 'plain'}.{season}", own or fresh or pool)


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
