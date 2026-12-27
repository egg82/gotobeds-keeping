"""Lettice's day-26 coat visit at the counter, after her first visit was served or let go."""
from collections.abc import Callable

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.guided import unheld

LIB = shipped()
WORLD = LIB.world()
COATS = ("lettice_coat", "lettice_coat_held")


def until(state: engine.State, done: Callable[[engine.State], bool]) -> engine.State:
    """`state` with each beat let go, or the slot ended, until `done` holds."""
    for _ in range(121):
        if done(state):
            return state
        state = engine.apply(state, unheld(state, WORLD, engine.Next() if engine.counter(state, WORLD) else engine.EndSlot()), WORLD)
    raise AssertionError("never reached")


def at(*beats: str) -> Callable[[engine.State], bool]:
    return lambda s: engine.counter(s, WORLD) in beats


def coat_after(serve: engine.Serve | None) -> engine.State:
    """The day-26 coat visit at the counter, after serving Lettice's first visit with `serve` (None lets her go)."""
    state = until(engine.replay(1, (), WORLD), at("lettice_dream"))
    if serve is not None:
        state = engine.apply(state, serve, WORLD)
    return until(state, at(*COATS))
