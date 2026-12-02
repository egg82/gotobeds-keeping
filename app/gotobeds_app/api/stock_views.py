"""The shop's stock and the recipes it can make now, as the play routes show them."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from .counter_views import CounterRemedyView, IngredientView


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


class InputView(BaseModel):
    ingredient: IngredientView
    count: int
    """How many of it the recipe takes from stock."""


class RecipeView(BaseModel):
    """A recipe the `make` command accepts now."""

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


def stock_view(state: engine.State, content: engine.Content) -> list[StockView]:
    ingredients = {i.id: i for i in content.ingredients}
    remedies = {r.id: r for r in content.remedies}
    out: list[StockView] = []
    for item, n in state.stock:
        if item in ingredients:
            i = ingredients[item]
            out.append(StockView(id=item, kind="ingredient", name=i.name, icon=i.icon, count=n))
        else:
            out.append(StockView(id=item, kind="remedy", name=remedies[item].name, icon=remedies[item].icon, count=n))
    return out


def recipes_view(state: engine.State, world: engine.World) -> list[RecipeView]:
    ingredients = {i.id: i for i in world.content.ingredients}
    remedies = {r.id: r for r in world.content.remedies}
    return [RecipeView(id=r.id, makes=CounterRemedyView(id=r.makes, name=remedies[r.makes].name), hours=engine.hours_now(state, r), author="you" if r.author == "you" else "ebba", forgotten=r.id in state.forgotten,
                       inputs=[InputView(ingredient=IngredientView(id=x, name=ingredients[x].name, icon=ingredients[x].icon),
                                         count=n) for x, n in r.inputs])
            for r in engine.makeable(state, world)]
