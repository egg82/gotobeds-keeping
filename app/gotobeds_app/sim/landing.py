"""An empty slot is never offered (docs/decisions.md, "Every played day is worth playing"): wherever ending a slot or a
wait lands, there is something in it, read from what the engine offers the page, unless content has run out or a
morning has work open (a wait stays the player's choice)."""

from gotobeds_app.engine import Slot, State, World, counter, makeable, night_work

from .violation import EMPTY_SLOT, Violation


def _offers_something(state: State, world: World) -> bool:
    return (counter(state, world) is not None or bool(makeable(state, world))
            or any(not o.promised or (o.owes is not None and state.held(o.owes) > 0) for o in state.ledger)
            or any(w.refused is None for w in night_work(state, world)))


def check_landing(state: State, world: World) -> list[Violation]:
    played = world.content.days.played
    if not played or state.day > played[-1].day or (state.slot is Slot.MORNING and state.ledger):
        return []
    if _offers_something(state, world):
        return []
    return [Violation(EMPTY_SLOT, f"day {state.day} {state.slot.value} is offered with nothing in it")]
