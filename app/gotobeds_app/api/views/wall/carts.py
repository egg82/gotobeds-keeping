"""What a promise's wall note says of the cart and of the unit set aside for another promise (docs/decisions/trade.md,
"The cart's lots turn in a fixed order"; docs/decisions/counter.md, "A promised remedy is set aside, and collected"): the
next cart that brings an input the shop lacks, the last one that did before the promise lapsed, and the move of a unit set
aside for someone else. Each is a field, with the words from the content's lines."""

from pydantic import BaseModel

from .... import engine
from ....engine.content.date_text import day_text
from ...day_views import DayView, day_at
from ...line_views import LineView, line_view
from ..items import CounterRemedyView, IngredientView, PersonView, person


class CartDayView(BaseModel):
    """A cart day carrying an input the shop lacks for a promise."""

    ingredient: IngredientView
    day: DayView
    line: LineView
    """The note's line for it, filled: `good` the ingredient and `due` the day as the ledger names it ("Tuesday 17 February")."""


class MoveView(BaseModel):
    """The unit set aside for another promise for the same remedy, which a `move_aside` command naming this promise as
    `visit` and `source` as `source` would take."""

    source: str
    """The other commission's visit id: what `move_aside` names as `source`."""
    villager: PersonView
    """Who it is set aside for now."""
    remedy: CounterRemedyView


def _short(state: engine.State, world: engine.World, remedy: str) -> list[IngredientView]:
    recipe = engine.recipe_for(world, remedy)
    names = {i.id: i for i in world.content.ingredients}
    return [] if recipe is None else [IngredientView(id=x, name=names[x].name, icon=names[x].icon) for x, n in recipe.inputs if state.held(x) < n]


def _view(state: engine.State, world: engine.World, line: str, one: IngredientView, day: int, good: str) -> CartDayView:
    shown = day_at(state, world, day)
    return CartDayView(ingredient=one, day=shown, line=line_view(world.content, line, state, {"good": good, "due": day_text(engine.day_facts(state, world, day), engine.years_ahead(state, world, day))}))


def next_cart(state: engine.State, world: engine.World, remedy: str, due: int) -> CartDayView | None:
    """The soonest cart day, today's included until the night, up to `due`, that brings an input of `remedy` the shop lacks."""
    lots = world.content.lots
    first = state.day + (state.slot is engine.Slot.NIGHT)
    found = [(d, one) for one in _short(state, world, remedy) for d in engine.cart_days(world, one.id, first, due)[:1]]
    if lots is None or not found:
        return None
    day, one = min(found, key=lambda f: f[0])
    return _view(state, world, lots.needs, one, day, one.name[0].lower() + one.name[1:])


def missed_cart(state: engine.State, world: engine.World, visit: str, remedy: str, due: int) -> CartDayView | None:
    """For a pool promise lapsing, the last cart day inside its window (its `promise_days` back from `due`, up to today)
    that carried an input of `remedy` the shop lacks."""
    pool, lots = world.content.customers, world.content.lots
    if lots is None or pool is None or pool.promise_days is None or visit not in pool.visits:
        return None
    found = [(d, one) for one in _short(state, world, remedy) for d in engine.cart_days(world, one.id, due - pool.promise_days, min(due, state.day))[-1:]]
    if not found:
        return None
    day, one = max(found, key=lambda f: f[0])
    return _view(state, world, lots.missed, one, day, one.name)


def move_offer(state: engine.State, world: engine.World, visit: str) -> MoveView | None:
    """The unit set aside for another open promise for the remedy `visit` is owed, when moving it here would be accepted
    now (`engine.move_source`)."""
    owed = engine.owed(state, visit)
    source = engine.move_source(state, visit)
    if owed is None or source is None:
        return None
    villager = next(v.villager for v in world.content.visits if v.id == source)
    name = next(r.name for r in world.content.remedies if r.id == owed.owes)
    return MoveView(source=source, villager=person(world.content, villager), remedy=CounterRemedyView(id=owed.owes or "", name=name))
