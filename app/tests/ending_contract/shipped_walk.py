"""The shipped world, and a save walked to the ending day that never works a night."""
from functools import cache

from gotobeds_app.engine import Decline, EndSlot, Name, Next, State, World, apply, counter, new_game
from gotobeds_app.services import shipped


@cache
def shipped_world() -> World:
    return shipped().world()


@cache
def walk(decline: frozenset[str] = frozenset()) -> State:
    """A save that never works a night, declining the offers in `decline` and letting every other visitor go, at the
    ending day's first beat."""
    w = shipped_world()
    assert w.content.endings is not None
    state = apply(new_game(1, w), Name("Ann", "she"), w)
    while state.day < w.content.endings.day:
        beat = counter(state, w)
        state = apply(state, EndSlot() if beat is None else Decline(beat) if beat in decline else Next(), w)
    return state


def beats(state: State, limit: int = 20) -> list[str]:
    """The beats that come to the counter from `state`, in order, until none is there."""
    w, out = shipped_world(), list[str]()
    while (beat := counter(state, w)) is not None and len(out) < limit:
        out.append(beat)
        state = apply(state, Next(), w)
    return out
