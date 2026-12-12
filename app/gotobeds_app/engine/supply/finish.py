"""The hours of a counter remedy's cheapest finish, which `no_counter_time` asks the open counter slots to hold
(`slots.py`, `counter_time_left`), and the one check at serve over its refusals: `book_away` or `no_counter_time`."""

from ..content import Recipe
from ..marsh.assessor import book_back, by_heart
from ..slots import counter_room, counter_time_left
from ..state import State
from .schedule import recipe_for
from ..world import World


def hours_now(state: State, recipe: Recipe) -> int:
    """The hours `Make(recipe)` costs at `state`: the entry for the times it has been made, the last once past them."""
    return recipe.hours[min(dict(state.made).get(recipe.id, 0), len(recipe.hours) - 1)]


def cheapest_finish(state: State, world: World, remedy: str) -> tuple[int, ...]:
    """The hours of each step that finishes `remedy` from `state`, in order, each done in one slot: the cheapest sourcing
    of each input the shop lacks, then the make. Empty for a remedy no recipe makes."""
    recipe = recipe_for(world, remedy)
    if recipe is None:
        return ()
    steps = [min(s.hours for s in world.content.sourcing if any(x == item for x, _ in s.brings))
             for item, n in recipe.inputs if state.held(item) < n
             and any(x == item for s in world.content.sourcing for x, _ in s.brings)]
    return (*steps, hours_now(state, recipe))


def finish_refusal(state: State, world: World, due: int, remedy: str) -> str | None:
    """Why `remedy` cannot be finished by `due`, or None when it can: each step of its cheapest finish fits a counter slot's
    hours, and its make falls on a day the book is home unless the recipe is known by heart. `book_away` when the book
    is away on every day with counter hours left, `no_counter_time` when a book-home day exists but the hours do not fit."""
    recipe = recipe_for(world, remedy)
    away = recipe is not None and not by_heart(state, recipe)

    def barred(day: int) -> bool:
        return away and book_back(state, world, day) is not None
    if counter_time_left(state, world, due, cheapest_finish(state, world, remedy), barred):
        return None
    room = counter_room(state, world, due)
    return "book_away" if room and all(barred(d) for d, _ in room) else "no_counter_time"


def book_return(state: State, world: World, due: int) -> int | None:
    """The day the book comes back after the last day through `due` with counter hours left, which is when a `book_away`
    refusal lifts; None when no such day has the book away."""
    room = counter_room(state, world, due)
    return None if not room else book_back(state, world, room[-1][0])
