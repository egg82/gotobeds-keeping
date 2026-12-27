"""The shipped counter from a planted morning: `morning` is the state, `beats_at_counter` the beats that come to it, and
Wat's fourth visit and second offer for the tests that serve them. A state starts on the visit's day, since walking there
costs the whole spring."""
from dataclasses import replace
from gotobeds_app.services import shipped
from gotobeds_app.engine import SLOT_HOURS, Hung, Next, Serve, Slot, State, apply, counter
from gotobeds_app.engine.standing.ways import reach

from tests.content.customers.story_world import story_world

LIB = shipped()
WORLD = story_world(LIB, apart=("lettice_smoke",))  # first in day 247's afternoon, ahead of Wat's second offer
VISITS = {v.id: v for v in LIB.content.visits}


def morning(day: int, **fields: object) -> State:
    return replace(State(seed=1, day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0), **fields)


def beats_at_counter(state: State) -> list[str]:
    out: list[str] = []
    while (beat := counter(state, WORLD)) is not None:
        out.append(beat)
        state = apply(state, Next(), WORLD)
    return out


def _condition(visit: str, remedy: str) -> str:
    case = LIB.cases[VISITS[visit].case or ""]
    return next(c for c, rs in case.treats.items() if remedy in rs)


def serve(state: State, visit: str, remedy: str) -> State:
    return apply(state, Serve(visit, _condition(visit, remedy), remedy), WORLD)


KIT = Hung("kit", 240, ("wat",))
FIRST, AGAIN = "wat_teaches_calling", "wat_teaches_again"


def way_open(state: State) -> bool:
    found = reach(state, WORLD, "wat")
    assert found is not None
    return found.open
