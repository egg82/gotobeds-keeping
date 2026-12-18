"""The one check at serve of whether a counter remedy can be finished by its due day, over its refusals:
`not_known_in_time`, `book_away` or `no_counter_time`."""

from collections.abc import Callable

from ..content import Recipe
from ..day import ORDER, Slot
from ..marsh.assessor import book_back, by_heart
from ..slots import counter_room, counter_slots
from ..standing.recipes import pool_owes, recipe_known
from .bed import grown, tended
from .cap import clip
from .comes import comes_in, is_lot
from ..state import State
from .schedule import recipe_for
from ..world import World


def hours_now(state: State, recipe: Recipe) -> int:
    """The hours `Make(recipe)` costs at `state`: the entry for the times it has been made, the last once past them."""
    return recipe.hours[min(dict(state.made).get(recipe.id, 0), len(recipe.hours) - 1)]


def _plan(state: State, world: World, due: int, recipe: Recipe, barred: Callable[[int, Slot], bool]) -> bool:
    """Whether the missing inputs can be sourced and `recipe` made, in order, in the open counter slots through `due`, each
    sourcing only where `source.comes_in` and `Source` allow it (the slot, a cart day, a lot once a day, a herb bed once a
    week and what it has grown: `bed.py`, `pays` held, the hours, what a `cap` lets in: `cap.py`) and the make last, in a slot `barred` does not bar. A sourcing goes in the earliest slot that takes it,
    which is never worse than a later one (it only brings the make's earliest slot sooner), so only the choice of sourcing
    and of what pays for it is searched (a sourcing that brings what an unpaid one wants counts as a step): a few inputs, a few
    sourcings each."""
    slots = counter_slots(state, world, due)
    names = {x for s in world.content.sourcing for x, _ in s.brings} | {w for s in world.content.sourcing for w in s.wants}
    names |= {x for x, _ in recipe.inputs}
    have = {x: state.held(x) for x in names}

    def missing(stock: dict[str, int], coming: tuple[tuple[int, str, int], ...]) -> list[str]:
        return [x for x, n in recipe.inputs if stock[x] + sum(c for _, y, c in coming if y == x) < n
                and any(x == y for s in world.content.sourcing for y, _ in s.brings)]

    def go(at: int, left: tuple[int, ...], stock: dict[str, int], coming: tuple[tuple[int, str, int], ...],
           bought: frozenset[tuple[str, int]], depth: int) -> bool:
        need = missing(stock, coming)
        if not need:
            ready = max((d for d, _, _ in coming), default=0)
            return any(slots[j][0] >= ready and left[j] >= hours_now(state, recipe) and not barred(slots[j][0], slots[j][1])
                       for j in range(at, len(slots)))
        if depth == 0:
            return False
        wanted = set(need)
        for s in world.content.sourcing:
            if any(x in need for x, _ in s.brings) and not any(stock[w] + sum(c for _, y, c in coming if y == w) > 0 for w in s.wants):
                wanted |= set(s.wants)
        for s in sorted((s for s in world.content.sourcing if any(x in wanted for x, _ in s.brings)), key=lambda s: s.hours):
            tried: set[str | None] = set()
            for j in range(at, len(slots)):
                day, slot, _ = slots[j]
                if left[j] < s.hours or not comes_in(world, s, day, slot) or (s.id, day) in bought or tended(world, s, bought, day):
                    continue
                held = {x: n + sum(c for d, y, c in coming if y == x and d <= day) for x, n in stock.items()}
                for pay in ([None] if not s.wants else [w for w in s.wants if held[w] > 0]):
                    if pay in tried:
                        continue
                    tried.add(pay)
                    after = dict(held)
                    if pay is not None:
                        after[pay] -= 1
                    later = tuple(c for c in coming if c[0] > day)
                    arriving = tuple((day + s.arrives_in_days, x, c) for x, c in s.brings)
                    if s.arrives_in_days == 0:
                        for x, c in clip(s, lambda y: after.get(y, 0), grown(world, s, bought, day)):
                            after[x] = after.get(x, 0) + c
                        arriving = ()
                    spent = left[:j] + (left[j] - s.hours,) + left[j + 1:]
                    if go(j, spent, after, later + arriving, bought | {(s.id, day)} if is_lot(world, s) or s.supply.kind == "herb_bed" else bought, depth - 1):
                        return True
        return False
    return go(0, tuple(h for _, _, h in slots), have, (), frozenset(state.bought), len(recipe.inputs) + 2)


def finish_refusal(state: State, world: World, due: int, remedy: str) -> str | None:
    """Why `remedy` cannot be finished by `due`, or None when it can: each missing input sourced where the engine lets its
    sourcing happen (`_plan`), then the make in a slot the recipe is known in (`standing/recipes.py`), on a day the book is
    home unless the recipe is known by heart. A recipe the pool can owe (`pool_owes`) is known once the promise asked about
    owes its remedy, so it is known in every slot. `not_known_in_time` when the recipe is known in none of the counter slots
    with hours left, `book_away` when the book is away on every day with them, `no_counter_time` otherwise. A remedy no
    recipe makes is never refused."""
    recipe = recipe_for(world, remedy)
    if recipe is None:
        return None if counter_room(state, world, due) else "no_counter_time"
    away = not by_heart(state, recipe)
    known = pool_owes(world, recipe) or recipe_known(state, world, recipe)

    def unknown(day: int, slot: Slot) -> bool:
        return not known and (day, ORDER.index(slot)) < (recipe.known_day, ORDER.index(recipe.known_slot))

    def barred(day: int, slot: Slot) -> bool:
        return unknown(day, slot) or (away and book_back(state, world, day) is not None)
    if _plan(state, world, due, recipe, barred):
        return None
    room = counter_slots(state, world, due)
    if room and all(unknown(d, s) for d, s, _ in room):
        return "not_known_in_time"
    return "book_away" if room and all(away and book_back(state, world, d) is not None for d, _, _ in room) else "no_counter_time"


def book_return(state: State, world: World, due: int) -> int | None:
    """The day the book comes back after the last day through `due` with counter hours left, which is when a `book_away`
    refusal lifts; None when no such day has the book away."""
    room = counter_room(state, world, due)
    return None if not room else book_back(state, world, room[-1][0])
