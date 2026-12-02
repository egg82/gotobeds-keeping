"""Introducing the shop (docs/decisions.md, "Every mechanic is pointed at once, the first time it is needed"): the step
the page shows now, the bar's controls still greyed, and the two commands that move them. Nothing here gates another
command or spends time: a step pending, or a control greyed, never makes a command refuse.

With the save's switch on (`State.introducing`), the step now is the first in content order not yet done whose `when`
holds, only while nobody is at the counter, so a step never interrupts a visit or a guided First, and only one to a
slot: once a step has been on screen in a slot, the rest wait for a later one. Content order puts first what the player
must do now (the slot passing, on a done slot). Each `when` is a field of the state:

- `note_on_wall`: a commission or a want stands on the ledger.
- `wait_offered`: the settled counter offers a wait (`supply/blocked.py`).
- `want_makeable`: a want's recipe can be made now.
- `want_at_night`: it is night, and a want's recipe is known and its inputs held, so it could be made by day.
- `night_work`: it is night and the back room holds work: a working owed or a ring to renew.
- `night_short`: it is night, staying up is accepted, and some owed working needs more hours than the night has left.
- `quiet`: the slot holds nothing more (`passing/empty.py`, `is_empty`).
- `slot_passes`: the slot holds nothing more; the step points at the pass itself, so it alone does not hold the slot.

`Introduce(intro)`: refused `unknown_intro` for an id the content lacks and `already_introduced` for one done; otherwise
the step is recorded with today, the slot, and whether it was the step on screen (a greyed control tapped early uses up no
slot). A save named before introductions counts every step with `greys` as done (`State.bar_introduced`). `IntroduceShop(on)`: refused
`unchanged` when the switch already reads `on`. The record is kept while the switch is off."""

from dataclasses import replace

from ..back_room.call import call_work
from ..back_room.forgetting import forget_work
from ..back_room.night import night_work
from ..back_room.release import release_work
from ..back_room.renewal import renewals
from ..back_room.stay_up import stay_up_offer
from ..commands import Introduce, IntroduceShop
from ..content import Introduction
from ..day import Slot
from ..endings.after import frozen
from ..errors import Refused
from ..make import known_recipes, makeable
from ..passing.empty import is_empty
from ..state import State
from ..supply.blocked import blocked_wait
from ..world import World
from .order import counter
from .wants import standing

SHORT = "not_enough_hours"


def done(state: State, intro: Introduction) -> bool:
    return (state.bar_introduced and intro.greys) or any(i == intro.id for i, _, _, _ in state.introduced)


def _shown_here(state: State) -> bool:
    """A step has been on screen in this slot already."""
    return any(shown and (d, s) == (state.day, state.slot) for _, d, s, shown in state.introduced)


def _work(state: State, world: World) -> list[str | None]:
    """Why each piece of the night's owed work would be refused (None: it can be done now)."""
    return [w.refused for w in (*night_work(state, world), *release_work(state, world), *call_work(state, world),
                                *forget_work(state, world))]


def _could_make(state: State, world: World) -> bool:
    known = {r.id: r for r in known_recipes(state, world)}
    wanted = [known[w.recipe] for _, w in standing(state, world) if w.recipe in known]
    return any(all(state.held(x) >= n for x, n in r.inputs) for r in wanted)


def holds(state: State, world: World, when: str) -> bool:
    """Whether the moment `when` names is now."""
    night = state.slot is Slot.NIGHT
    match when:
        case "note_on_wall":
            return bool(state.ledger or state.wants)
        case "wait_offered":
            wait = blocked_wait(state, world)
            return wait is not None and wait.preview is not None
        case "want_makeable":
            recipes = {r.id for r in makeable(state, world)}
            return any(w.recipe in recipes for _, w in standing(state, world))
        case "want_at_night":
            return night and _could_make(state, world)
        case "night_work":
            return night and (bool(_work(state, world)) or bool(renewals(state, world)))
        case "night_short":
            offer = stay_up_offer(state, world)
            return night and offer is not None and offer.refused is None and SHORT in _work(state, world)
        case "quiet" | "slot_passes":
            return is_empty(state, world)
        case _:
            return False


def step(state: State, world: World) -> Introduction | None:
    """The step the page shows now, or None: the switch is off, an ending is fixed, someone is at the counter, or no
    step not yet done has its moment now."""
    if not state.introducing or frozen(state) or counter(state, world) is not None or _shown_here(state):
        return None
    return next((s for s in world.content.introductions if not done(state, s) and holds(state, world, s.when)), None)


def holds_slot(state: State, world: World) -> bool:
    """A step is pending that the slot waits on: any but the one about the slot passing."""
    now = step(state, world)
    return now is not None and now.when != "slot_passes"


def greyed(state: State, world: World) -> tuple[Introduction, ...]:
    """The steps for the bar's controls still greyed, in content order; none with the switch off."""
    if not state.introducing:
        return ()
    return tuple(s for s in world.content.introductions if s.greys and not done(state, s))


def introduce(state: State, world: World, command: Introduce) -> State:
    intro = next((s for s in world.content.introductions if s.id == command.intro), None)
    if intro is None:
        raise Refused("unknown_intro")
    if done(state, intro):
        raise Refused("already_introduced")
    now = step(state, world)
    shown = now is not None and now.id == intro.id
    return replace(state, introduced=(*state.introduced, (intro.id, state.day, state.slot, shown)))


def switch(state: State, command: IntroduceShop) -> State:
    if state.introducing == command.on:
        raise Refused("unchanged")
    return replace(state, introducing=command.on)
