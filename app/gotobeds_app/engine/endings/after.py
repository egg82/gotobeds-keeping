"""Play once an ending is fixed on `State.ending` (docs/decisions/endings.md, "Once an ending is fixed, play is its own
scenes"): that ending's own scenes, what they write (`scene_step`), and the days passing to reach them. Nothing else
changes the save: `apply` accepts only the
commands of `STILL` (`refusal`), every listing of work, making, sourcing or sitting offers nothing (`frozen`), and a dawn
lapses no commission, gives no ring way and brings no sourcing (`passing/dawn.py`), so the ledger and the wall stand as
they stood when the ending was fixed.

Which beats come (`beats_on`): on the walk's dawn (`standing/costs.py`, `walk_day`) the marsh ending's `scenes` come in
the morning and nothing else comes that day, the shop being empty (bar a return already queued, which plays first,
`pick.py`, `fix`); on any day after the one the ending was fixed on,
only the beats whose `when` is about that ending (`names_ending`: its `ending`, its `door`, or a `fiction` it
carries); before then, every beat placed. Once the last years are paid the walk is certain, so the days after its dawn
read as the marsh's from that night on, before the dawn fixes it: what looks ahead (the calendar, `passing/reach.py`)
never counts a beat that cannot come. An ending with no scenes (`has_scenes`) has nothing to play after its day, so
its ending day's afternoon ends on its `card`, a plain scene saying so, that no `when` can hold back. In the slot of an
ending's closing scenes its close comes first (`close.py`, `with_close`), and once that slot is done play is over.

What a scene writes as it is seen (`scene_step`, by its `step`; the content checks give a step only to a scene keyed
on an ending): `forget_ebba` blanks the label of every recipe as a memory spent, with no working recorded
(`standing/costs.py`, `blank_all`), and sets `State.forgot_ebba`; `write_labels` writes every blank label back in,
emptying `State.forgotten` (the mastery the blanking reset stays reset); `keep_blank_label` and `keep_named_label` set
`State.kept_label`, and `keep_label` sets it to the scene's own id, whose `label` the counter shows (The shop's)."""

from dataclasses import replace

from ..commands import Command, EndSlot, Next, WaitFor
from ..content import Content, EndingType, Scene
from ..day import Slot
from ..passing.beat_state import when_of
from ..standing.costs import blank_all, walk_day
from ..state import State
from ..world import World
from .close import close_scenes, over, with_close
from .pick import names_ending

STILL = (Next, EndSlot, WaitFor)
"""The commands accepted once an ending is fixed: a scene stepped through, and the days passed to the next."""
ENDING_REACHED = "ending_reached"
GAME_OVER = "game_over"
"""Every command's refusal once play is over (`close.py`, `over`): the end card is all there is."""


def frozen(state: State) -> bool:
    """An ending is fixed: nothing but its scenes and the days passing changes the save."""
    return state.ending is not None


def refusal(state: State, world: World, command: Command) -> str | None:
    """`GAME_OVER` for any command once play is over; `ENDING_REACHED` for a command outside `STILL` once an ending is
    fixed; None otherwise."""
    if frozen(state) and over(state, world):
        return GAME_OVER
    return ENDING_REACHED if frozen(state) and not isinstance(command, STILL) else None


KEPT = {"keep_blank_label": "blank", "keep_named_label": "her_name"}
"""The `State.kept_label` each keeping step writes."""


def scene_step(state: State, world: World, scene: Scene) -> State:
    """`state` with what seeing `scene` writes beyond its result."""
    if scene.step == "forget_ebba":
        return replace(blank_all(state, tuple(r.id for r in world.content.recipes)), forgot_ebba=True)
    if scene.step == "write_labels":
        return replace(state, forgotten=())
    if scene.step == "keep_label":
        return replace(state, kept_label=scene.id)
    return state if scene.step is None else replace(state, kept_label=KEPT[scene.step])


def _fixed_on(state: State, world: World) -> int | None:
    """The day the ending was fixed: the walk's dawn for the marsh, the content's ending day for any other."""
    if state.ending is None:
        return None
    endings = world.content.endings
    return walk_day(state, world) if state.ending.kind == "marsh" else None if endings is None else endings.day


def about_ending(world: World, beat: str, ending_id: str) -> bool:
    """`beat`'s `when` is about ending `ending_id` (`names_ending`): one of that ending's own scenes."""
    when = when_of(world, beat)
    return when is not None and any(c.on_ending and names_ending(world.content, c, ending_id) for c in when.conditions)


def has_scenes(content: Content, ending: EndingType) -> bool:
    """The ending has scenes to play: its own `scenes`, or a visit or scene whose `when` names it, by the lookup that
    lets such a beat come after the ending is fixed (`names_ending`). The close every ending shares is none of its own."""
    shared = close_scenes(content)
    return bool(ending.scenes) or any(
        c.on_ending and names_ending(content, c, ending.id)
        for entry in (*content.visits, *content.scenes) if entry.when is not None and entry.id not in shared
        for c in entry.when.conditions)


def _card(state: State, world: World, day: int, slot: Slot) -> tuple[str, ...]:
    """The card of the ending fixed, on the ending day's afternoon, while that ending has no scenes."""
    endings = world.content.endings
    if endings is None or state.ending is None or day != endings.day or slot is not Slot.AFTERNOON:
        return ()
    ending = next((e for e in endings.endings if e.id == state.ending.id), None)
    return () if ending is None or ending.card is None or has_scenes(world.content, ending) else (ending.card,)


def beats_on(state: State, world: World, day: int, slot: Slot, beats: tuple[str, ...]) -> tuple[str, ...]:
    """What of `beats`, those placed in `slot` on `day` with their riders, comes there."""
    endings = world.content.endings
    marsh = None if endings is None else endings.of_kind("marsh")
    walk = walk_day(state, world)
    if marsh is not None and day == walk and (state.ending is None or state.ending.kind == "marsh"):
        return with_close(state, world, marsh.scenes, marsh.id) if slot is Slot.MORNING else ()
    if state.ending is None and marsh is not None and walk is not None:
        fixed, fixing = walk, marsh.id
    else:
        fixed, fixing = _fixed_on(state, world), None if state.ending is None else state.ending.id
    if fixing is None or fixed is None or day <= fixed:
        placed = beats + _card(state, world, day, slot)
        return placed if state.ending is None else with_close(state, world, placed, state.ending.id)
    return with_close(state, world, tuple(b for b in beats if about_ending(world, b, fixing)), fixing)
