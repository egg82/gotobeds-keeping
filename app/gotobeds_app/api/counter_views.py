"""The counter and the ledger as the play routes show them, built from the engine's values and the world's content."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from .day_views import DayView, day_view
from .line_views import LineView, line_view


class PersonView(BaseModel):
    """A villager."""

    id: str
    name: str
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
    owed: list[OwedView]
    """For a counter remedy this trade takes: the owed commissions, in ledger order, that the shop could no longer all
    hand over after it; empty for an ingredient, a remedy the trade leaves alone, or when stock still covers them."""


class TradeView(BaseModel):
    """What a trade visit offers and asks."""

    offers: list[IngredientView]
    wants: list[CounterRemedyView]
    """Counter remedies the villager takes for what they offer."""
    hours: int
    """Hours of the slot a `trade` command spends."""
    takeable: bool
    """A `trade` command would be accepted now: the shop holds one of `wants` and the slot has the hours."""
    holdings: list[HoldingView]
    """Each of `offers`, then each of `wants`, with what the shop holds before and after."""


class PageView(BaseModel):
    """A villager's page in the account book: the shopkeeper's entries, and Ebba's labels for them in her hand."""

    villager: PersonView
    trades: str
    """What they trade in kind."""
    history: list[str]
    """The shopkeeper's entries, in order."""
    ebba: list[str]
    """Ebba's labels for them, in her hand; may be empty."""


class PickView(BaseModel):
    """One of an ask visit's picks, offered before the asking is finished."""

    pick: str
    """What a `choose` command names as `pick`."""
    name: str


class CounterView(BaseModel):
    """The beat at the counter: a visit or a scene, and what to show of it now."""

    beat: str
    """The visit or scene id: what `serve` and `trade` name as `visit` for a visit."""
    kind: Literal["diagnosis", "trade", "ask", "scene"]
    who: list[PersonView]
    """Who is there: the visit's villager, or a scene's cast."""
    lines: list[LineView]
    """The lines to show now, in order: a diagnosis visit's opening then request, a trade's or ask's opening, a scene's
    lines."""
    case: str | None
    """A diagnosis visit's case id, for `GET /api/cases/{case_id}`; None for any other beat."""
    guided: bool | None
    """A diagnosis visit's `guided` flag (its request links to the table); None for any other beat."""
    trade: TradeView | None
    """A trade visit's offer; None for any other beat."""
    picks: list[PickView] | None
    """An ask visit's picks, in order, each taken by a `choose` command; None for any other beat."""
    pages: list[PageView]
    """The account-book pages to open beside the visitor before the visit begins: one for each of `who` the save has
    not met at the counter before, in `who` order; empty once everyone here has been met."""
    guides_make: str | None
    """A scene's recipe id whose making the page guides while the scene is here and the recipe is in `recipes` (making's
    guided First); None for any other beat."""


class LedgerView(BaseModel):
    """An open commission: a diagnosis visit left unserved, or diagnosed and owed its remedy, until the end of `due`."""

    visit: str
    villager: PersonView
    due: DayView
    """The last day it may be served or handed over, with that day's date fields."""
    owes: CounterRemedyView | None
    """The remedy promised at its diagnosis, still to be handed over; None otherwise."""
    works: str | None
    """The ring promised a threading at its diagnosis (a `wall` ring id), done by `thread` at night; None otherwise.
    With `owes` also None, the commission is undiagnosed (servable)."""
    handable: bool
    """A `hand_over` command naming `visit` would be accepted now: it is owed and the remedy is in stock."""


def person(content: engine.Content, villager_id: str) -> PersonView:
    v = next(v for v in content.villagers if v.id == villager_id)
    return PersonView(id=v.id, name=v.name, portrait=v.portrait)


def pages_view(state: engine.State, content: engine.Content, who: tuple[str, ...]) -> list[PageView]:
    met = engine.met(state, content)
    pages = {p.villager: p for p in content.book.pages}
    return [PageView(villager=person(content, v), trades=pages[v].trades, history=list(pages[v].history), ebba=list(pages[v].ebba))
            for v in who if v not in met and v in pages]


def _accepted(state: engine.State, command: engine.Command, world: engine.World) -> bool:
    try:
        engine.apply(state, command, world)
    except engine.Refused:
        return False
    return True


def trade_view(state: engine.State, world: engine.World, visit: engine.Visit) -> TradeView:
    ingredients = {i.id: i for i in world.content.ingredients}
    remedies = {r.id: r for r in world.content.remedies}
    takeable = _accepted(state, engine.Trade(visit.id), world)
    after = engine.apply(state, engine.Trade(visit.id), world) if takeable else state
    known = engine.known_recipes(state, world)

    def owed_short(item: str) -> list[OwedView]:
        if after.held(item) >= state.held(item):
            return []
        owing = [o for o in state.ledger if o.owes == item]
        return [OwedView(villager=person(world.content, next(v.villager for v in world.content.visits if v.id == o.visit)),
                         left_after=after.held(item)) for n, o in enumerate(owing, 1) if after.held(item) < n]

    def holding(item: str, name: str, kind: Literal["ingredient", "remedy"]) -> HoldingView:
        makes = dict.fromkeys(r.makes for r in known if any(x == item for x, _ in r.inputs))
        used = [CounterRemedyView(id=m, name=remedies[m].name) for m in makes]
        label = remedies[item].label if kind == "remedy" else None
        return HoldingView(id=item, name=name, kind=kind, held_now=state.held(item), held_after=after.held(item), used_in=used,
                           label=label, owed=owed_short(item) if kind == "remedy" else [])

    return TradeView(offers=[IngredientView(id=i, name=ingredients[i].name, icon=ingredients[i].icon) for i in visit.offers],
                     wants=[CounterRemedyView(id=r, name=remedies[r].name) for r in visit.wants], hours=engine.TRADE_HOURS,
                     takeable=takeable,
                     holdings=[*(holding(i, ingredients[i].name, "ingredient") for i in visit.offers),
                               *(holding(r, remedies[r].name, "remedy") for r in visit.wants)])


def counter_view(state: engine.State, world: engine.World) -> CounterView | None:
    beat = engine.counter(state, world)
    if beat is None:
        return None
    content = world.content
    visit = next((v for v in content.visits if v.id == beat), None)
    if visit is None:
        scene = next(s for s in content.scenes if s.id == beat)
        return CounterView(beat=beat, kind="scene", who=[person(content, c) for c in scene.cast],
                           lines=[line_view(content, ln, state) for ln in scene.lines], case=None, guided=None, trade=None,
                           picks=None, guides_make=scene.guides_make,
                           pages=pages_view(state, content, scene.cast))
    diagnosis = visit.kind == "diagnosis"
    ids = (*visit.opening, *visit.request) if diagnosis else visit.opening
    picks = [PickView(pick=p.outcome, name=p.name) for p in visit.picks] if visit.kind == "ask" else None
    trade = trade_view(state, world, visit) if visit.kind == "trade" else None
    kind: Literal["diagnosis", "trade", "ask"] = "diagnosis" if diagnosis else "ask" if visit.kind == "ask" else "trade"
    return CounterView(beat=beat, kind=kind, who=[person(content, visit.villager)],
                       lines=[line_view(content, ln, state) for ln in ids], case=visit.case if diagnosis else None,
                       guided=visit.guided if diagnosis else None, trade=trade, picks=picks,
                       guides_make=None,
                       pages=pages_view(state, content, (visit.villager,)))


def ledger_entry(state: engine.State, world: engine.World, visit_id: str, due: int) -> LedgerView:
    """The commission for `visit_id` due on `due`, with what `state` owes it, if anything."""
    visit = next(v for v in world.content.visits if v.id == visit_id)
    owed = engine.owed(state, visit_id)
    owes = None
    if owed is not None and owed.owes is not None:
        owes = CounterRemedyView(id=owed.owes, name=next(r.name for r in world.content.remedies if r.id == owed.owes))
    works = next((o.works for o in state.ledger if o.visit == visit_id), None)
    return LedgerView(visit=visit_id, villager=person(world.content, visit.villager), due=day_view(world.calendar.facts(due)),
                      owes=owes, works=works, handable=owes is not None and _accepted(state, engine.HandOver(visit_id), world))


def ledger_view(state: engine.State, world: engine.World) -> list[LedgerView]:
    return [ledger_entry(state, world, o.visit, o.due) for o in state.ledger]


def said_lines(before: engine.State, after: engine.State, command: engine.Command,
               world: engine.World) -> tuple[list[LineView], str | None]:
    """What a successful command makes someone say, and what it meets: the outcome reply of a `serve` that concludes
    the visit or of a `hand_over`, or of the diagnosis whose promised threading a `thread` did; a `serve` that leaves
    the visit owed says its `promised` line, if any, meeting nothing yet; a `make` stopped by a kept input says its
    unchanged line (meeting nothing); a `choose` says its pick's lines, meeting nothing yet; any other says nothing."""
    if isinstance(command, engine.Thread):
        entry = next(o for o in before.ledger if o.visit == command.visit)
        reply = next(v for v in world.content.visits if v.id == command.visit).on_outcome[entry.outcome or ""]
        return [line_view(world.content, reply.line, after)], reply.meets
    if isinstance(command, engine.Choose):
        visit = next(v for v in world.content.visits if v.id == command.visit)
        pick = next(p for p in visit.picks if p.outcome == command.pick)
        return [line_view(world.content, ln, after) for ln in pick.lines], None
    if isinstance(command, engine.Make):
        recipe = next(r for r in world.content.recipes if r.id == command.recipe)
        line = recipe.unchanged if engine.stopped(world, recipe) else None
        return ([line_view(world.content, line, after)] if line is not None else []), None
    if not isinstance(command, engine.Serve | engine.HandOver):
        return [], None
    visit = next(v for v in world.content.visits if v.id == command.visit)
    concluded = dict(after.results).get(visit.id)
    if concluded is not None:
        reply = visit.on_outcome[concluded]
        return [line_view(world.content, reply.line, after)], reply.meets
    owed = next((o for o in after.ledger if o.visit == visit.id and o.promised), None)
    promised = visit.on_outcome[owed.outcome].promised if owed is not None and owed.outcome is not None else None
    return ([line_view(world.content, promised, after)] if promised is not None else []), None
