"""Wat at the counter on day 40 with Mother Sedge's three rings, served with a given outcome."""
from collections.abc import Callable
from functools import cache

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.guided import unheld

LIB = shipped()
WORLD = LIB.world()
VISIT = "wat_sedge_rings"


def until(state: engine.State, done: Callable[[engine.State], bool]) -> engine.State:
    """`state` with each beat let go, or the slot ended, until `done` holds."""
    for _ in range(200):
        if done(state):
            return state
        state = engine.apply(state, unheld(state, WORLD, engine.Next() if engine.counter(state, WORLD) else engine.EndSlot()), WORLD)
    raise AssertionError("never reached")


@cache
def wat_at_counter() -> engine.State:
    """Everyone before him let go, until Wat is at the counter on day 40."""
    return until(engine.new_game(1, WORLD), lambda s: engine.counter(s, WORLD) == VISIT)


def served(outcome: str) -> engine.State:
    [condition] = [c for c, rs in LIB.cases[VISIT].treats.items() if outcome in rs]
    return engine.apply(wat_at_counter(), engine.Serve(VISIT, condition, outcome), WORLD)
