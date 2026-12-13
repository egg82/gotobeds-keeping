"""What a promise's wall note says of the cart and of the unit set aside for another promise (docs/decisions/trade.md,
"The cart's lots turn in a fixed order"; docs/decisions/counter.md, "A promised remedy is set aside, and collected"): the
next cart that brings an input the shop lacks, the inputs no cart brings before the promise falls due, the last cart that
did before the promise lapsed, and the move of a unit set aside for someone else. Each is a field, with the words from
the content's lines. A cart lot bought today is no longer on the cart."""

from pydantic import BaseModel

from .... import engine
from ....engine.content.date_text import day_text
from ....engine.supply.comes import SOURCING_SLOT
from ....engine.supply.lots import lots_on
from ...day_views import DayView, day_at
from ...line_views import LineView, line_view
from ..items import CounterRemedyView, IngredientView, PersonView, person
from .squeeze import first_name


class CartDayView(BaseModel):
    """A cart day carrying an input the shop lacks for a promise."""

    ingredient: IngredientView
    day: DayView
    line: LineView
    """The note's line for it, filled: `good` the ingredient and `due` the day as the ledger names it ("Tuesday 17 February");
    for today's cart, "Needs mustard seed · Josiah's cart, this afternoon"."""
    last: LineView | None
    """When this is the only cart left that brings the ingredient before the promise falls due (today's or a later one), the clause
    the note ends the cart's line with ("No other cart brings it before this falls due."); None otherwise."""


class NoCartView(BaseModel):
    """An input the shop lacks for a promise whose first source is the cart, with no cart left to bring it before the
    promise falls due."""

    ingredient: IngredientView
    line: LineView
    """The note's line for it, in place of the cart's days: "No cart brings camphor before this falls due."."""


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


def _lower(name: str) -> str:
    return name[0].lower() + name[1:]


def _view(state: engine.State, world: engine.World, line: str, one: IngredientView, day: int,
          more: dict[str, str] | None = None, last: str | None = None) -> CartDayView:
    shown = day_at(state, world, day)
    fills = {"good": _lower(one.name), "due": day_text(engine.day_facts(state, world, day), engine.years_ahead(state, world, day))}
    return CartDayView(ingredient=one, day=shown, line=line_view(world.content, line, state, {**fills, **(more or {})}),
                       last=None if last is None else line_view(world.content, last, state))


def _carts_left(state: engine.State, world: engine.World, ingredient: str, due: int) -> tuple[int, ...]:
    """The cart days from today (tomorrow at night) through `due` that bring `ingredient`, less today's when the lots that
    bring it were bought today."""
    first = state.day + (state.slot is engine.Slot.NIGHT)
    bought = {s for s, d in state.bought if d == state.day}
    return tuple(d for d in engine.cart_days(world, ingredient, first, due)
                 if d != state.day or any(s.id not in bought and ingredient in (x for x, _ in s.brings) for s in lots_on(world, d)))


def next_cart(state: engine.State, world: engine.World, remedy: str, due: int) -> CartDayView | None:
    """The soonest cart day left (`_carts_left`), up to `due`, that brings an input of `remedy` the shop lacks: today's cart
    is named for now ("this afternoon"), and the only one left in the window says no other brings it."""
    lots = world.content.lots
    found = [(d, one) for one in _short(state, world, remedy) for d in _carts_left(state, world, one.id, due)[:1]]
    if lots is None or not found:
        return None
    day, one = min(found, key=lambda f: f[0])
    last = lots.last if len(_carts_left(state, world, one.id, due)) == 1 else None
    if day != state.day:
        return _view(state, world, lots.needs, one, day, last=last)
    return _view(state, world, lots.needs_today, one, day, {"slot": SOURCING_SLOT.value}, last)


def no_cart(state: engine.State, world: engine.World, remedy: str, due: int) -> list[NoCartView]:
    """Each input of `remedy` the shop lacks whose content lists the cart's event first, when no cart is left to bring it
    up to `due` (`_carts_left`), in the recipe's order."""
    lots = world.content.lots
    if lots is None:
        return []
    firsts = {i.id: i.supplies[0] for i in world.content.ingredients if i.supplies}
    return [NoCartView(ingredient=one, line=line_view(world.content, lots.none_left, state, {"good": _lower(one.name)}))
            for one in _short(state, world, remedy)
            if (s := firsts.get(one.id)) is not None and s.kind == "event" and s.ref == lots.event and not _carts_left(state, world, one.id, due)]


def unbought_last(state: engine.State, world: engine.World) -> list[LineView]:
    """For each open promise in ledger order whose last cart in its window is on the cart now with its lot unbought, the line
    saying no other cart brings what it lacks before it is due (`engine.cart_days`); empty when none is."""
    lots = world.content.lots
    if lots is None:
        return []
    remedies = {r.id: r for r in world.content.remedies}
    return [line_view(world.content, lots.unbought_last, state,
                      {"good": _lower(one.name), "who": first_name(world, o.visit), "remedy": _lower(remedies[o.owes].name)})
            for o in state.ledger if o.owes is not None and not o.set_aside and state.held(o.owes) == 0
            for one in _short(state, world, o.owes) if _carts_left(state, world, one.id, o.due) == (state.day,)]


def missed_cart(state: engine.State, world: engine.World, visit: str, remedy: str, due: int) -> CartDayView | None:
    """For a pool promise lapsing, the last cart day inside its window (its `promise_days` back from `due`, up to today)
    that carried an input of `remedy` the shop lacks. When that day's lot of it was bought and a later make set aside for
    another promise takes it (`_went_into`), the line says whose remedy it went into."""
    pool, lots = world.content.customers, world.content.lots
    if lots is None or pool is None or pool.promise_days is None or visit not in pool.visits:
        return None
    found = [(d, one) for one in _short(state, world, remedy) for d in engine.cart_days(world, one.id, due - pool.promise_days, min(due, state.day))[-1:]]
    if not found:
        return None
    day, one = max(found, key=lambda f: f[0])
    into = _went_into(state, world, visit, one.id, day)
    if into is None:
        return _view(state, world, lots.missed, one, day)
    return _view(state, world, lots.missed_into, one, day, into)


def _went_into(state: engine.State, world: engine.World, visit: str, ingredient: str, day: int) -> dict[str, str] | None:
    """The first make on or after `day` set aside for a promise other than `visit` (`State.made_for`) whose recipe takes
    `ingredient`, as the `who` and `remedy` fills, when a lot bringing it was bought on `day`; None otherwise."""
    lots = {s.id for s in lots_on(world, day) if ingredient in (x for x, _ in s.brings)}
    if not any(s in lots and d == day for s, d in state.bought):
        return None
    recipes = {r.id: r for r in world.content.recipes}
    for other, recipe, made in state.made_for:
        if other != visit and made >= day and ingredient in (x for x, _ in recipes[recipe].inputs):
            who = person(world.content, world.content.visit_by_id[other].villager).name.split(" ")[0]
            made = next(r for r in world.content.remedies if r.id == recipes[recipe].makes)
            return {"who": who, "remedy": made.noun or _lower(made.name)}
    return None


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
