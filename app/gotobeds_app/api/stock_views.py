"""The shop's stock and the recipes it can make now, as the play routes show them."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from ..engine.supply.needs import held_for
from .counter_views import CounterRemedyView, IngredientView
from .day_views import DayView, day_at
from .views.items import PersonView, ebba_notes, person, price_view, unrestockable
from .views.sourcing import HeldForView, held_for_view
from .views.sources import NeedView, need_views
from .views.wall.carts import CartDayView, NoCartView, next_cart, no_cart


class StockView(BaseModel):
    """Something the shop holds."""

    id: str
    """An ingredient or counter remedy id: what `make`'s inputs and a trade's `wants` name."""
    kind: Literal["ingredient", "remedy"]
    name: str
    icon: str | None
    """The item's cut icon sprite id, or None."""
    count: int
    """How many the shop holds; at least 1 (nothing held is not listed)."""
    no_more: bool
    """As `HoldingView.no_more`: nothing makes or brings this remedy in again."""
    ebba_notes: list[str]
    """As `HoldingView.ebba_notes`."""


class InputView(BaseModel):
    ingredient: IngredientView
    count: int
    """How many of it the recipe takes from stock."""


class ForView(BaseModel):
    """An owed commission a remedy being made can be set aside for: what `make` names as `aside`."""

    visit: str
    villager: PersonView
    due: DayView
    """The last day of the commission, as the ledger shows it."""
    cart_next: CartDayView | None
    """The cart line the commission's wall note says for what the shop lacks to make its remedy (`LedgerView.cart_next`): the
    sheet's needs line when this one is chosen. None when no cart in its window brings it."""
    no_cart: list[NoCartView]
    """The lines for what no cart brings before it falls due (`LedgerView.no_cart`); empty while a cart does."""


class RecipeView(BaseModel):
    """A recipe the `make` command accepts now, or would but for the hours or the stock (`refused`)."""

    id: str
    """What `make` names as `recipe`."""
    makes: CounterRemedyView
    inputs: list[InputView]
    """In the recipe's order."""
    author: Literal["ebba", "you"]
    """Whose hand the recipe is in: Ebba's book, or the shopkeeper's own, drawn in their hand."""
    forgotten: bool
    """Its memory is spent: its label on Ebba's jar is blank until it is made again, which costs `hours` as at the first make."""
    hours: int
    """Hours of the slot `make` spends: stated before the player commits, and exactly what it costs now (it falls as the
    recipe is made more often)."""
    refused: Literal["not_enough_hours", "slot_closed", "not_in_stock"] | None
    """Why `make` would be refused now for the hours or the stock alone (the slot has fewer left than `hours`, is shut,
    or the shop holds too few of an input), the code the `make` command gives, the hours' before the stock's: the sheet
    shows it stood down, with the hours left or what it needs. None when `make` accepts it."""
    missing: list[NeedView]
    """The inputs the shop holds too few of now (`short` above 0), each with where it comes from, in the recipe's order;
    empty when the stock covers it. Set whenever the stock falls short, even when `refused` gives the
    hours' code."""
    owed_to: list[ForView]
    """The owed commissions, in ledger order, that the remedy it makes could be set aside for at once (`make` with
    `aside`): each owes that remedy and has none set aside. Empty when nobody is owed it: it goes to the shelf. The make
    sheet asks who it is for whenever this is not empty, the shelf being the other answer."""
    preselected: str | None
    """The visit of `owed_to`'s one commission when there is exactly one, chosen until the player changes it; None with
    none or with two or more, where nothing is chosen until the player picks."""
    held_for: list[HeldForView]
    """Each of `inputs` the shop holds that is held for an open promise (the supplies sheet's rule), with each such promise,
    in `inputs` then ledger order, leaving out the promise this recipe's remedy is owed to. A make may still spend it: the
    sheet names the promise before the player commits."""


def stock_view(state: engine.State, content: engine.Content) -> list[StockView]:
    ingredients = {i.id: i for i in content.ingredients}
    remedies = {r.id: r for r in content.remedies}
    last = unrestockable(content)
    out: list[StockView] = []
    for item, n in state.stock:
        if item in ingredients:
            i = ingredients[item]
            out.append(StockView(id=item, kind="ingredient", name=i.name, icon=i.icon, count=n, no_more=False, ebba_notes=[]))
        else:
            out.append(StockView(id=item, kind="remedy", name=remedies[item].name, icon=remedies[item].icon, count=n, no_more=item in last,
                                  ebba_notes=ebba_notes(content, item)))
    return out


def _for(state: engine.State, world: engine.World, recipe: engine.Recipe) -> list[ForView]:
    if engine.stopped(world, recipe):
        return []
    visits = world.content.visit_by_id
    return [ForView(visit=o.visit, villager=person(world.content, visits[o.visit].villager),
                    due=day_at(state, world, o.due), cart_next=next_cart(state, world, recipe.makes, o.due),
                    no_cart=no_cart(state, world, recipe.makes, o.due))
            for o in state.ledger if o.owes == recipe.makes and not o.set_aside]


def recipes_view(state: engine.State, world: engine.World) -> list[RecipeView]:
    ingredients = {i.id: i for i in world.content.ingredients}
    remedies = {r.id: r for r in world.content.remedies}
    ready = {r.id for r in engine.makeable(state, world)}
    out: list[RecipeView] = []
    for r in world.content.recipes:
        refused = None if r.id in ready else engine.stood_down(state, world, r)
        if r.id not in ready and refused is None:
            continue
        owed = _for(state, world, r)
        out.append(RecipeView(id=r.id, makes=CounterRemedyView(id=r.makes, name=remedies[r.makes].name), hours=engine.hours_now(state, r),
                              refused=refused, missing=[n for n in need_views(state, world, r.inputs) if n.short > 0],
                              author="you" if r.author == "you" else "ebba", forgotten=r.id in state.forgotten,
                              inputs=[InputView(ingredient=IngredientView(id=x, name=ingredients[x].name, icon=ingredients[x].icon),
                                                count=n) for x, n in r.inputs],
                              owed_to=owed, preselected=owed[0].visit if len(owed) == 1 else None,
                              held_for=[held_for_view(world, price_view(world, x), o) for x, _ in r.inputs
                                        for o in held_for(state, world, x) if o.owes != r.makes]))
    return out
