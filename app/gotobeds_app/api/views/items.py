"""The shapes every play view shares: a villager, an ingredient, a counter remedy, and what the shop holds of one thing
before and after a command, with what it is for and which owed commissions it would leave short."""

from typing import Literal

from pydantic import BaseModel

from ... import engine


class PersonView(BaseModel):
    """A villager."""

    id: str
    name: str
    called: str
    """What the shop calls them in a label or a sentence (`engine.called_name`): the page says this and never cuts the
    full `name` itself."""
    portrait: str | None
    """A sprite id among the cut faces, or None when no owned face fits yet."""


class IngredientView(BaseModel):
    id: str
    name: str
    icon: str | None
    """A sprite id among the cut icons, or None when no owned icon fits yet."""


class CounterRemedyView(BaseModel):
    id: str
    name: str


class PriceView(BaseModel):
    """Something a trade or a sourcing takes in return."""

    id: str
    name: str
    kind: Literal["ingredient", "remedy"]


def price_view(world: engine.World, item: str) -> PriceView:
    """`item`, a counter remedy or an ingredient, as a `PriceView`."""
    remedy = next((r for r in world.content.remedies if r.id == item), None)
    if remedy is not None:
        return PriceView(id=item, name=remedy.name, kind="remedy")
    return PriceView(id=item, name=next(i.name for i in world.content.ingredients if i.id == item), kind="ingredient")


class OwedView(BaseModel):
    """A commission on the ledger that handing a remedy over would leave short."""

    villager: PersonView
    left_after: int
    """What the shop would hold of the remedy after the trade, fewer than the commissions owed it need."""


class HoldingView(BaseModel):
    """What the shop holds of one thing a trade moves, now and once the trade is taken."""

    id: str
    """An ingredient id (an item the visitor offers) or a counter remedy id (one they want)."""
    name: str
    kind: Literal["ingredient", "remedy"]
    held_now: int
    held_after: int
    """What `trade` would leave in stock; the same as `held_now` when `takeable` is false or this remedy is not the one
    the trade takes (the first of `wants` the shop holds)."""
    used_in: list[CounterRemedyView]
    """The remedies the shopkeeper knows now that take this ingredient, in recipe order; empty when none is known yet,
    and always empty for a counter remedy (no recipe takes one)."""
    label: str | None
    """Ebba's label for a counter remedy: what it treats and for whom; None for an ingredient or when she left none."""
    no_more: bool
    """A counter remedy nothing in the game makes or brings in again, so what the shop holds is all there will be; False
    for an ingredient and for any remedy a recipe, trade, payment, rarity or sourcing can restock."""
    ebba_notes: list[str]
    """Ebba's book lines about this remedy, drawn under its `no_more` line, quoted as hers: the lines of the book page whose
    `remedy` names it. Empty unless `no_more`, and for an ingredient."""
    owed: list[OwedView]
    """For a counter remedy this trade takes: the owed commissions with none set aside, in ledger order, that the shop
    could no longer all set one aside for after it (one set aside is out of stock, spoken for); empty for an
    ingredient, a remedy the trade leaves alone, or when stock still covers them."""


def unrestockable(content: engine.Content) -> frozenset[str]:
    """The counter remedies nothing in the content brings into stock after day one: no recipe makes one, no trade
    offers one, no reply pays one, no term's rarity brings one and no sourcing (a cart lot) brings one."""
    arrives = {r.makes for r in content.recipes}
    arrives |= {x for v in content.visits for x in v.offers}
    arrives |= {x for v in content.visits for r in v.on_outcome.values() for x, _ in (*r.pays, *(b for t in r.terms for b in t.brings))}
    arrives |= {x for s in content.sourcing for x, _ in s.brings}
    return frozenset(r.id for r in content.remedies if r.id not in arrives)


def ebba_notes(content: engine.Content, remedy: str) -> list[str]:
    """Ebba's lines on the book page that names `remedy` (its `remedy` field), for the row under a no-more remedy; empty
    when none names it or something restocks it."""
    if remedy not in unrestockable(content):
        return []
    return [line for p in content.book.pages if p.remedy == remedy for line in p.ebba]


def person(content: engine.Content, villager_id: str) -> PersonView:
    v = next(v for v in content.villagers if v.id == villager_id)
    return PersonView(id=v.id, name=v.name, called=engine.called_name(content, v.id), portrait=v.portrait)


def _owed_short(state: engine.State, after: engine.State, world: engine.World, item: str) -> list[OwedView]:
    if after.held(item) >= state.held(item):
        return []
    owing = [o for o in state.ledger if o.owes == item and not o.set_aside]
    return [OwedView(villager=person(world.content, next(v.villager for v in world.content.visits if v.id == o.visit)),
                     left_after=after.held(item)) for n, o in enumerate(owing, 1) if after.held(item) < n]


def holding_view(state: engine.State, after: engine.State, world: engine.World, item: str,
                 kind: Literal["ingredient", "remedy"]) -> HoldingView:
    """What the shop holds of `item` in `state` and in `after` (the state the command would leave), the remedies the
    shopkeeper knows in `state` that take it, its label, and for a remedy the owed commissions it would leave short."""
    remedies = {r.id: r for r in world.content.remedies}
    name = remedies[item].name if kind == "remedy" else next(i.name for i in world.content.ingredients if i.id == item)
    known = engine.known_recipes(state, world)
    makes = dict.fromkeys(r.makes for r in known if any(x == item for x, _ in r.inputs))
    used = [CounterRemedyView(id=m, name=remedies[m].name) for m in makes]
    label = remedies[item].label if kind == "remedy" else None
    return HoldingView(id=item, name=name, kind=kind, held_now=state.held(item), held_after=after.held(item), used_in=used,
                       label=label,
                       no_more=kind == "remedy" and item in unrestockable(world.content),
                       ebba_notes=ebba_notes(world.content, item) if kind == "remedy" else [], owed=_owed_short(state, after, world, item) if kind == "remedy" else [])
