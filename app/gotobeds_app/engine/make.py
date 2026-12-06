"""Making a known remedy at the front counter (the design doc's "Brewing (known)"; docs/decisions/days.md, "Time is
spent, never raced"): one command from the recipe book, costing the recipe's stated hours, turning ingredients from
stock into one counter remedy.

`Make(recipe)` refusals, checked in this order (a refusal changes nothing):

- `unknown_recipe`: no recipe has that id, or it is not known yet: a recipe is known from its `known_day`'s
  `known_slot` onward (later slots that day, and every later day), or from the moment a scene whose `guides_make` names
  it is at the counter (Ebba's label teaches the sleep tea straight after Bryony's visit), and after it is seen.
- `wrong_slot`: the night is the back room's; only the morning and afternoon are front-counter slots.
- `book_away`: the Assessor has Ebba's recipe book (`marsh/assessor.py`, `book_back`) and the recipe is not known by
  heart (`by_heart`: made until its hours reached the last entry of its list).
- `bad_hours`, `slot_closed`, `not_enough_hours`: the recipe's hours now (`hours_now`: they fall with `State.made`)
  refused as a `Wait` of that many would be.
- `not_in_stock`: some input is held fewer times than the recipe takes.
- `not_owed`, `already_set_aside`: with `aside`, the commission it names does not owe the remedy the recipe makes, or
  has one set aside already (`counter/aside.py`, `asidable`). A make of a recipe a kept input stops is refused
  `not_owed` too: it makes nothing to set aside.

Otherwise it spends those hours and takes every input from stock, recording each input it uses up on `State.used` the
first time and the recipe on `State.tried` (`standing/known.py`), then puts one `makes` remedy in stock, except when any
input is a `kept` ingredient (front-counter work does nothing to a kept thing): then the kept inputs stay in stock as
they were, the other inputs are still used up, nothing is made, and the recipe's `unchanged` line is what the shop
says (`stopped` is true). With `aside`, the remedy made is set aside for that commission at once. A make that makes a remedy counts in `State.made` and relearns a forgotten recipe (`standing/costs.py`): it costs
the first-make hours, since forgetting reset the count. Whether it is stopped keys on the `kept` field alone. Either way
a want for the recipe leaves the ledger (`counter/wants.py`).
"""

from dataclasses import replace
from typing import Literal

from .commands import Make
from .counter.aside import aside, asidable
from .counter.visits import counter
from .counter.wants import made
from .content import Recipe
from .day import ORDER, Slot
from .errors import Refused
from .marsh.assessor import book_back, by_heart
from .slots import spend
from .standing.known import tried, use
from .state import State
from .stock import put, take
from .world import World
from .endings.after import frozen

COUNTER_SLOTS = (Slot.MORNING, Slot.AFTERNOON)


def _known(state: State, world: World, recipe: Recipe) -> bool:
    if (state.day, ORDER.index(state.slot)) >= (recipe.known_day, ORDER.index(recipe.known_slot)):
        return True
    guides = {s.id for s in world.content.scenes if s.guides_make == recipe.id}
    return counter(state, world) in guides or any(b in guides and r == "seen" for b, r in state.results)


def known_recipes(state: State, world: World) -> tuple[Recipe, ...]:
    """The recipes the shopkeeper knows at `state`'s day and slot, in data order, makeable now or not."""
    return tuple(r for r in world.content.recipes if _known(state, world, r))


def hours_now(state: State, recipe: Recipe) -> int:
    """The hours `Make(recipe)` costs at `state`: the entry for the times it has been made, the last once past them."""
    return recipe.hours[min(dict(state.made).get(recipe.id, 0), len(recipe.hours) - 1)]


def _mastered(state: State, recipe: Recipe) -> State:
    """`state` with the recipe made once more and the latest make; a forgotten recipe made again is relearned."""
    counts = dict(state.made)
    counts[recipe.id] = counts.get(recipe.id, 0) + 1
    return replace(state, made=tuple(sorted(counts.items())),
                   last_made=(*(r for r in state.last_made if r != recipe.id), recipe.id),
                   forgotten=tuple(r for r in state.forgotten if r != recipe.id))


def stopped(world: World, recipe: Recipe) -> bool:
    """An input is a kept ingredient, so making it leaves the kept inputs unchanged and makes nothing."""
    kept = {x.id for x in world.content.ingredients if x.kept}
    return any(x in kept for x, _ in recipe.inputs)


def make(state: State, world: World, command: Make) -> State:
    recipe = next((r for r in world.content.recipes if r.id == command.recipe), None)
    if recipe is None or not _known(state, world, recipe):
        raise Refused("unknown_recipe")
    if state.slot not in COUNTER_SLOTS:
        raise Refused("wrong_slot")
    if not by_heart(state, recipe) and book_back(state, world, state.day) is not None:
        raise Refused("book_away")
    if command.aside is not None and stopped(world, recipe):
        raise Refused("not_owed")
    entry = None if command.aside is None else asidable(state, command.aside, recipe.makes)
    after = take(spend(state, world, hours_now(state, recipe)), recipe.inputs)
    kept = {x.id for x in world.content.ingredients if x.kept}
    after = made(tried(use(after, tuple(x for x, _ in recipe.inputs if x not in kept)), recipe.id), world, recipe.id)
    if stopped(world, recipe):
        return put(after, tuple((x, n) for x, n in recipe.inputs if x in kept))
    after = put(_mastered(after, recipe), ((recipe.makes, 1),))
    return after if entry is None else aside(after, entry)


def makeable(state: State, world: World) -> tuple[Recipe, ...]:
    """The recipes `Make` would accept now, in data order: the page offers these and no others."""
    return tuple(r for r in world.content.recipes if accepts(state, world, r))


def accepts(state: State, world: World, recipe: Recipe) -> bool:
    """`Make(recipe)` would be accepted now: `recipe` is one `makeable` lists."""
    if frozen(state):
        return False
    try:
        make(state, world, Make(recipe.id))
    except Refused:
        return False
    return True


HoursRefusal = Literal["slot_closed", "not_enough_hours"]


def refused_for_hours(state: State, world: World, recipe: Recipe) -> HoursRefusal | None:
    """The code `Make(recipe)` is refused with now when only the hours refuse it (`slot_closed`, `not_enough_hours`):
    every check before the hours passes and the shop holds the inputs. None when it is accepted or refused otherwise."""
    if frozen(state):
        return None
    try:
        make(state, world, Make(recipe.id))
    except Refused as refused:
        reason = refused.reason
    else:
        return None
    if reason not in ("slot_closed", "not_enough_hours"):
        return None
    try:
        take(state, recipe.inputs)
    except Refused:
        return None
    return "slot_closed" if reason == "slot_closed" else "not_enough_hours"


StandDown = Literal["slot_closed", "not_enough_hours", "not_in_stock"]


def stood_down(state: State, world: World, recipe: Recipe) -> StandDown | None:
    """The code `Make(recipe)` is refused with now when only the hours or the stock stand in the way: every check before
    the hours passes. The hours are checked first, so a make short of both gives the hours' code. None when it is
    accepted or refused otherwise (not known, the night, the book away, an ending fixed)."""
    if frozen(state):
        return None
    try:
        make(state, world, Make(recipe.id))
    except Refused as refused:
        reason = refused.reason
    else:
        return None
    return "slot_closed" if reason == "slot_closed" else "not_enough_hours" if reason == "not_enough_hours" \
        else "not_in_stock" if reason == "not_in_stock" else None


def short_of(state: State, inputs: tuple[tuple[str, int], ...]) -> tuple[tuple[str, int], ...]:
    """Each of `inputs` the shop holds fewer of than it takes, with how many more it needs, in their order."""
    return tuple((x, n - state.held(x)) for x, n in inputs if state.held(x) < n)
