"""Wants on the ledger (docs/decisions.md, "A slot with nothing more in it closes on a vignette"): something the shop
wants that a calendar event will bring, put there by a scene's `wants` as it is seen (Wilf's eels and the empty salt
jar). A want is shown, never owed: it holds no slot, never lapses and moves no trust. It goes when a `Make` of its recipe
is committed, or when the player turns it down (`Decline` naming the scene). The counter's wait reads it
(`supply/blocked.py`).

`standing(state, world)`: the standing wants, as (scene id, `Want`), in the order seen."""

from dataclasses import replace

from ..content.model_days import Want
from ..state import State
from ..world import World


def _want_of(world: World, scene: str) -> Want | None:
    return next((s.wants for s in world.content.scenes if s.id == scene), None)


def standing(state: State, world: World) -> tuple[tuple[str, Want], ...]:
    return tuple((s, w) for s in state.wants if (w := _want_of(world, s)) is not None)


def put_up(state: State, world: World, scene: str) -> State:
    """`state` with `scene`'s want on the ledger, if it has one not already there."""
    if _want_of(world, scene) is None or scene in state.wants:
        return state
    return replace(state, wants=(*state.wants, scene))


def made(state: State, world: World, recipe: str) -> State:
    """`state` without the wants for `recipe`: a make of it was committed."""
    return replace(state, wants=tuple(s for s, w in standing(state, world) if w.recipe != recipe))


def turn_down(state: State, scene: str) -> State:
    return replace(state, wants=tuple(s for s in state.wants if s != scene))
