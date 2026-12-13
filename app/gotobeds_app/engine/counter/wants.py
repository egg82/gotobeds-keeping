"""Wants on the ledger (docs/decisions/days.md, "A slot with nothing more in it closes on a vignette, and the odd one is
off"): something the shop wants that a calendar event will bring or, with no event, that the shop already has the
means for, put there by a scene's `wants` as it is seen (Wilf's
eels and the empty salt jar). A want is shown, never owed: it never lapses and moves no trust. While its recipe can be
made now it holds the slot (`passing/empty.py`, `holding`) until it is made, turned down, or first walked past: an
`EndSlot` with it open (`walk_past`), after which it stays on the wall and never holds a slot again. A want still
waiting on its goods holds nothing. It goes when a `Make` of its recipe is committed, or when the
player turns it down (`Decline` naming the scene). The counter's wait reads it (`supply/blocked.py`).

`standing(state, world)`: the standing wants, as (scene id, `Want`), in the order seen. `arrived(state, world, want)`:
the shop holds enough of every input of the want's recipe that its event brings, so its goods are no longer to come;
with no event, enough of every input."""

from ..content.model_days import Want
from ..state import State, replace
from ..world import World


def _want_of(world: World, scene: str) -> Want | None:
    return next((s.wants for s in world.content.scenes if s.id == scene), None)


def standing(state: State, world: World) -> tuple[tuple[str, Want], ...]:
    return tuple((s, w) for s in state.wants if (w := _want_of(world, s)) is not None)


def arrived(state: State, world: World, want: Want) -> bool:
    recipe = next(r for r in world.content.recipes if r.id == want.recipe)
    brings = {i.id for i in world.content.ingredients if any(s.kind == "event" and s.ref == want.event for s in i.supplies)}
    return all(state.held(x) >= n for x, n in recipe.inputs if want.event is None or x in brings)


def walked_past(state: State, scene: str) -> bool:
    return scene in state.wants_passed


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


def walk_past(state: State, scenes: tuple[str, ...]) -> State:
    """`state` with `scenes`' wants walked past for good; unchanged when `scenes` is empty."""
    if not scenes:
        return state
    return replace(state, wants_passed=(*state.wants_passed, *(s for s in scenes if s not in state.wants_passed)))
