"""Introducing the shop (docs/decisions/teaching.md, "Every mechanic is pointed at once, the first time it is needed"):
the step the page shows now, the bar's controls still greyed, and the two commands that move them. Nothing here gates
another command or spends time: a step pending, or a control greyed, never makes a command refuse.

With the save's switch on (`State.introducing`), the step now is the first in content order not yet done whose `when`
holds, and only while nobody is at the counter, so a step never interrupts a visit or a guided First. A step whose
moment is one of need (`AT_NEED`: the thing it points at is needed now) shows whenever that holds; one given ahead of
need shows only in a slot where no step has yet been on screen, so those come one to a quiet moment. Each `when` is a
field of the state:

- `note_on_wall`: a commission or a want stands on the ledger.
- `wait_offered`: the settled counter offers a wait (`supply/blocked.py`).
- `want_makeable`: a want's recipe can be made now.
- `want_at_night`: it is night, and a want's recipe is known and its inputs held, so it could be made by day.
- `night_work`: it is night and the back room holds work that can be done now: a working owed or a ring to renew, not
  one refused.
- `night_short`: it is night, staying up is accepted, and some owed working needs more hours than the night has left.
- `quiet`: the slot holds nothing more (`passing/empty.py`, `is_empty`).
- `end_needed`: the slot holds nothing more, or only sourcing holds it (`passing/empty.py`, `only_sourcing`): End is the
  one thing left to do in it, so it is needed now whether or not the slot is quiet.
- `slot_passes`: the slot holds nothing more; the step points at the pass itself, so it alone does not hold the slot.

`Introduce(intro)`: refused `unknown_intro` for an id the content lacks and `already_introduced` for one done; otherwise
the step is recorded with today, the slot, and whether it was the step on screen (a greyed control tapped early uses up no
slot). A save named before introductions counts every step with `greys` as done (`State.bar_introduced`). `IntroduceShop(on)`: refused
`unchanged` when the switch already reads `on`. The record is kept while the switch is off.

A thing the save has already used counts as introduced, in every save: as a command applies, `used` records each step
whose `points_at` that command used (`_uses`), not shown, until an ending is fixed. It changes nothing a command does."""

from ..back_room.doable import SHORT, refusals
from ..back_room.stay_up import stay_up_offer
from ..commands import (Burn, CallBack, Command, Decline, EndSlot, FindClue, HandOver, Introduce, IntroduceShop, LetItGo, Make, MoveAside, Renew,
                        SetAside, StayUp, Thread, Unthread, WaitFor)
from ..content import AT_NEED, Introduction
from ..day import Slot
from ..endings.after import frozen
from ..errors import Refused
from ..make import known_recipes, makeable
from ..passing.empty import is_empty, only_sourcing
from ..state import State, replace
from ..supply.blocked import blocked_wait
from ..world import World
from .order import counter
from .wants import standing


def done(state: State, intro: Introduction) -> bool:
    return (state.bar_introduced and intro.greys) or any(i == intro.id for i, _, _, _ in state.introduced)


def _shown_here(state: State) -> bool:
    """A step has been on screen in this slot already."""
    return any(shown and (d, s) == (state.day, state.slot) for _, d, s, shown in state.introduced)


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
            return night and None in refusals(state, world)
        case "night_short":
            offer = stay_up_offer(state, world)
            return night and offer is not None and offer.refused is None and SHORT in refusals(state, world)
        case "quiet" | "slot_passes":
            return is_empty(state, world)
        case "end_needed":
            return is_empty(state, world) or only_sourcing(state, world)
        case _:
            return False


def step(state: State, world: World) -> Introduction | None:
    """The step the page shows now, or None: the switch is off, an ending is fixed, someone is at the counter, or no
    step not yet done has its moment now."""
    if not state.introducing or frozen(state) or counter(state, world) is not None:
        return None
    free = not _shown_here(state)
    return next((s for s in world.content.introductions
                 if not done(state, s) and (free or s.when in AT_NEED) and holds(state, world, s.when)), None)


def tidy(state: State, world: World) -> Introduction | None:
    """The shelves' step for the first tidy tap, from the first day: the step pointing at the shelves while it is not
    done, with the switch on and no ending fixed. Whether its quiet moment has come does not matter."""
    if not state.introducing or frozen(state):
        return None
    return next((s for s in world.content.introductions if s.points_at == "open_shelves" and not done(state, s)), None)


def holds_slot(state: State, world: World) -> bool:
    """A step is pending that the slot waits on: any but the one about the slot passing."""
    now = step(state, world)
    return now is not None and now.when != "slot_passes"


def _pointed_at(state: State, world: World, step: Introduction) -> bool:
    """The control `step` greys has been introduced: by `step`, or, for End, by the step about the slot passing, which
    points at the same control on the bar."""
    return done(state, step) or (step.points_at == "end_slot" and any(
        s.points_at == "end_done_slot" and done(state, s) for s in world.content.introductions))


def greyed(state: State, world: World) -> tuple[Introduction, ...]:
    """The steps for the bar's controls still greyed, in content order; none with the switch off. A control ungreyed by
    another step (`_pointed_at`) still has its own step to come."""
    if not state.introducing:
        return ()
    return tuple(s for s in world.content.introductions if s.greys and not _pointed_at(state, world, s))


def introduce(state: State, world: World, command: Introduce) -> State:
    intro = next((s for s in world.content.introductions if s.id == command.intro), None)
    if intro is None:
        raise Refused("unknown_intro")
    if done(state, intro):
        raise Refused("already_introduced")
    now = step(state, world)
    shown = now is not None and now.id == intro.id
    return replace(state, introduced=(*state.introduced, (intro.id, state.day, state.slot, shown)))


def _offered(state: State, world: World, command: WaitFor) -> bool:
    wait = blocked_wait(state, world)
    return wait is not None and wait.id == command.target


def _on_wall(state: State, world: World, command: Decline) -> bool:
    return counter(state, world) != command.visit and (command.visit in state.wants or any(o.visit == command.visit for o in state.ledger))


def _wanted(state: State, world: World, command: Make) -> bool:
    return any(w.recipe == command.recipe for _, w in standing(state, world))


def _uses(before: State, world: World, command: Command) -> set[str]:
    """The targets `command` uses: End on a done slot (an EndSlot from a slot with nothing more in it), End (any other
    EndSlot), the mortar (a Make of a want's recipe), the back room (a working, a renewal or staying up), staying up, the
    offered wait (a WaitFor of it), the calendar (a WaitFor of anything else), the wall (SetAside, MoveAside, HandOver, or a
    Decline of a note on it) and the shelves (FindClue)."""
    match command:
        case EndSlot():
            return {"end_done_slot" if is_empty(before, world) else "end_slot"}
        case Make():
            return {"open_mortar"} if _wanted(before, world, command) else set()
        case Thread() | Unthread() | CallBack() | Burn() | Renew():
            return {"to_back_room"}
        case StayUp():
            return {"to_back_room", "stay_up"}
        case WaitFor():
            return {"wait_offer" if _offered(before, world, command) else "open_calendar"}
        case SetAside() | MoveAside() | HandOver():
            return {"wall"}
        case Decline():
            return {"wall"} if _on_wall(before, world, command) else set()
        case LetItGo():
            return {"wall"} if any(o.visit == command.visit for o in before.ledger) else {"to_back_room"}
        case FindClue():
            return {"open_shelves"}
        case _:
            return set()


def used(before: State, after: State, command: Command, world: World) -> State:
    """`after` with each step `command` used recorded as done (`_uses`), dated by `before`; unchanged when none, and once an
    ending is fixed, when the save changes only by its time and the ending's own scenes."""
    targets = set[str]() if frozen(before) else _uses(before, world, command)
    new = tuple((s.id, before.day, before.slot, False) for s in world.content.introductions
                if s.points_at in targets and not done(after, s))
    return replace(after, introduced=(*after.introduced, *new)) if new else after


def switch(state: State, command: IntroduceShop) -> State:
    if state.introducing == command.on:
        raise Refused("unchanged")
    return replace(state, introducing=command.on)
