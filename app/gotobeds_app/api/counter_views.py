"""The counter and the ledger as the play routes show them, built from the engine's values and the world's content."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from .day_views import DayView, day_view
from .views.blank_list import BlankListView, blank_list_view
from .views.items import CounterRemedyView, HoldingView, IngredientView, PersonView, holding_view, person
from .line_views import LineView, line_view
from .views.exits import exit_of
from .views.terms import TermView, offered_terms, taken_term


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


class OwingView(BaseModel):
    """What the shop owes someone at the counter, and whether it may be handed over now."""

    visit: str
    """The commission's visit id: what a `hand_over` command names as `visit`."""
    remedy: CounterRemedyView
    handable: bool
    """A `hand_over` command naming `visit` would be accepted now: the remedy is in stock."""
    leavable: bool
    """Letting them go without it is offered: False while the hand-over is the guided First's, which is the only live
    action."""


class CounterView(BaseModel):
    """The beat at the counter: a visit or a scene, and what to show of it now."""

    beat: str
    """The visit or scene id: what `serve` and `trade` name as `visit` for a visit."""
    kind: Literal["diagnosis", "trade", "ask", "scene"]
    who: list[PersonView]
    """Who is there: the visit's villager, or a scene's cast."""
    lines: list[LineView]
    """The lines to show now, in order: a diagnosis visit's opening then request, a trade's or ask's opening, a scene's
    lines; while a visit's terms are asked, the lines that promised its work (the command that promised it said them
    too)."""
    case: str | None
    """A diagnosis visit's case id, for `GET /api/cases/{case_id}`; None for any other beat."""
    guided: bool | None
    """A diagnosis visit's `guided` flag (its request links to the table); None for any other beat."""
    trade: TradeView | None
    """A trade visit's offer; None for any other beat."""
    picks: list[PickView] | None
    """An ask visit's picks, in order, each taken by a `choose` command; None for any other beat, and once one is taken."""
    pages: list[PageView]
    """The account-book pages to open beside the visitor before the visit begins: one for each of `who` the save has
    not met at the counter before, in `who` order; empty once everyone here has been met."""
    guides_make: str | None
    """A scene's recipe id whose making the page guides while the scene is here and the recipe is in `recipes` (making's
    guided First); None for any other beat."""
    terms: list[TermView] | None
    """While the visit here has promised night work and its terms are being asked: what may be asked for it, each taken
    by a `terms` command (the visit stays until one is, or it is let go, which asks nothing); None otherwise."""
    sealed_until: DayView | None
    """Set when this visit's work can be a night's and the Assessor's seal leaves no open night before it falls due:
    the first open night. A `serve` whose outcome owes night work is then refused `back_room_sealed`, and `picks` leaves
    out every pick that owes it. None otherwise."""
    declinable: bool
    """A `decline` command naming `beat` would be accepted now: the visit offers work and none is promised yet. False on
    a guided First's diagnosis visit, where only the guided action is offered (the engine would still accept it)."""
    deferrable: bool
    """A diagnosis visit may be let go for later (`next`), its commission staying on the wall: True for a diagnosis visit
    that is not a guided First, False for the guided one, where only the guided action is offered, and for any other beat."""
    blank_list: BlankListView | None
    """Ebba's list as her notes show it, the names in the shopkeeper's hand, for a scene that shows it beside its lines
    (the marsh ending's last); None for any other beat."""
    owing: OwingView | None
    """A remedy the shop owes one of `who` from a commission on the ledger, made or not yet; None when nothing is owed."""


class LedgerView(BaseModel):
    """An open commission: a diagnosis visit left unserved, or diagnosed and owed its remedy, until the end of `due`. None
    is listed once an ending is fixed."""

    visit: str
    villager: PersonView
    due: DayView
    """The last day it may be served or handed over, with that day's date fields."""
    owes: CounterRemedyView | None
    """The remedy promised at its diagnosis, still to be handed over; None otherwise."""
    works: str | None
    """The ring promised a threading at its diagnosis (a `wall` ring id), done by `thread` at night; None otherwise."""
    releases: str | None
    """The releasing promised at its diagnosis (an unthreading case id), done by `unthread` at night; None otherwise."""
    calls: str | None
    """The calling back promised at its diagnosis (a calling case id), done by `call_back` at night; None otherwise."""
    forgets: str | None
    """The forgetting promised at its diagnosis (a forgetting case id), done by `burn` at night; None otherwise. With
    `owes`, `works`, `releases` and `calls` also None, the commission is undiagnosed (servable)."""
    handable: bool
    """A `hand_over` command naming `visit` would be accepted now: it is owed and the remedy is in stock."""
    terms: list[TermView]
    """What may still be asked for its night work, each taken by a `terms` command, when it was promised from the wall:
    empty unless its terms are being asked (until the slot ends), and while its visit is at the counter, which offers
    them (`CounterView.terms`)."""
    taken: TermView | None
    """The term asked for its night work, paid when the work is done; None when none was asked."""
    declinable: bool
    """A `decline` command naming `visit` would be accepted now: it is not yet diagnosed or promised."""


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
    return TradeView(offers=[IngredientView(id=i, name=ingredients[i].name, icon=ingredients[i].icon) for i in visit.offers],
                     wants=[CounterRemedyView(id=r, name=remedies[r].name) for r in visit.wants], hours=engine.TRADE_HOURS,
                     takeable=takeable,
                     holdings=[*(holding_view(state, after, world, i, "ingredient") for i in visit.offers),
                               *(holding_view(state, after, world, r, "remedy") for r in visit.wants)])


def _owing(state: engine.State, world: engine.World, beat: str, who: tuple[str, ...]) -> OwingView | None:
    visits = {v.id: v for v in world.content.visits}
    for entry in state.ledger:
        owed = engine.owed(state, entry.visit)
        if entry.visit == beat or visits[entry.visit].villager not in who or owed is None or owed.owes is None:
            continue
        remedy = next(r for r in world.content.remedies if r.id == owed.owes)
        handable = _accepted(state, engine.HandOver(entry.visit), world)
        return OwingView(visit=entry.visit, remedy=CounterRemedyView(id=remedy.id, name=remedy.name), handable=handable,
                         leavable=not (handable and visits[entry.visit].guided))
    return None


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
                           picks=None, guides_make=scene.guides_make, terms=None, sealed_until=None, declinable=False, deferrable=False,
                           owing=_owing(state, world, beat, scene.cast), pages=pages_view(state, content, scene.cast),
                           blank_list=blank_list_view(state, world, True) if scene.shows_list else None)
    diagnosis = visit.kind == "diagnosis"
    guided = diagnosis and visit.guided
    asking = engine.asking_terms(state, visit.id)
    ids = (*visit.opening, *visit.request) if diagnosis else visit.opening
    shut = _sealed_until(state, world, visit)
    if asking is not None:
        ids = _promising(visit, asking.outcome or "")
    picks = [PickView(pick=p.outcome, name=p.name) for p in visit.picks
             if shut is None or not _night(visit.on_outcome.get(p.outcome))] if visit.kind == "ask" and asking is None else None
    trade = trade_view(state, world, visit) if visit.kind == "trade" else None
    kind: Literal["diagnosis", "trade", "ask"] = "diagnosis" if diagnosis else "ask" if visit.kind == "ask" else "trade"
    return CounterView(beat=beat, kind=kind, who=[person(content, visit.villager)],
                       lines=[line_view(content, ln, state) for ln in ids], case=visit.case if diagnosis else None,
                       guided=visit.guided if diagnosis else None, trade=trade, picks=picks,
                       guides_make=None, terms=offered_terms(state, world, visit.id), sealed_until=shut,
                       declinable=not guided and _accepted(state, engine.Decline(visit.id), world), deferrable=diagnosis and not guided,
                       pages=pages_view(state, content, (visit.villager,)), blank_list=None,
                       owing=_owing(state, world, beat, (visit.villager,)))


def _night(reply: engine.Reply | None) -> bool:
    return reply is not None and reply.at_night


def _sealed_until(state: engine.State, world: engine.World, visit: engine.Visit) -> DayView | None:
    if not any(_night(r) for r in visit.on_outcome.values()) or engine.night_open(state, world, engine.due_of(state, visit)):
        return None
    until = engine.sealed_until(state, world, state.day) or state.day
    return day_view(engine.day_facts(state, world, until))


def _promising(visit: engine.Visit, outcome: str) -> tuple[str, ...]:
    """The lines that promised `visit` its night work: the pick's lines for an ask, else the reply's `promised` lines."""
    if visit.kind == "ask":
        return next(p.lines for p in visit.picks if p.outcome == outcome)
    return visit.on_outcome[outcome].promised


def ledger_entry(state: engine.State, world: engine.World, visit_id: str, due: int) -> LedgerView:
    """The commission for `visit_id` due on `due`, with what `state` owes it, if anything."""
    visit = next(v for v in world.content.visits if v.id == visit_id)
    owed = engine.owed(state, visit_id)
    owes = None
    if owed is not None and owed.owes is not None:
        owes = CounterRemedyView(id=owed.owes, name=next(r.name for r in world.content.remedies if r.id == owed.owes))
    entry = next((o for o in state.ledger if o.visit == visit_id), None)
    works, releases, calls, forgets = ((None, None, None, None) if entry is None
                                       else (entry.works, entry.releases, entry.calls, entry.forgets))
    return LedgerView(visit=visit_id, villager=person(world.content, visit.villager), due=day_view(engine.day_facts(state, world, due)),
                      owes=owes, works=works, releases=releases, calls=calls, forgets=forgets,
                      handable=owes is not None and _accepted(state, engine.HandOver(visit_id), world),
                      terms=(offered_terms(state, world, visit_id) or []) if engine.counter(state, world) != visit_id else [],
                      taken=taken_term(state, world, visit_id),
                      declinable=_accepted(state, engine.Decline(visit_id), world))


def ledger_view(state: engine.State, world: engine.World) -> list[LedgerView]:
    """The open commissions; none once an ending is fixed, when the ledger is frozen and nothing on it falls due."""
    return [] if engine.frozen(state) else [ledger_entry(state, world, o.visit, o.due) for o in state.ledger]


def said_lines(before: engine.State, after: engine.State, command: engine.Command,
               world: engine.World) -> tuple[list[LineView], str | None]:
    """What `_said` gives, then the line showing a visitor go when the command sees one out (`views/exits.py`), so a visit ends
    on its exit and the door, never on the empty counter (docs/decisions.md, "Every visit ends with the visitor going")."""
    said, meets = _said(before, after, command, world)
    leaves = exit_of(before, after, command, world)
    return (said if leaves is None else [*said, line_view(world.content, leaves[0], after, leaves[1])]), meets


def _said(before: engine.State, after: engine.State, command: engine.Command,
          world: engine.World) -> tuple[list[LineView], str | None]:
    """What a successful command makes someone say, and what it meets: the outcome reply of a `serve` that concludes
    the visit or of a `hand_over`, or of the diagnosis whose promised work a `thread`, `unthread`, `call_back` or `burn`
    did; a `serve` that leaves
    the visit owed says its `promised` lines, meeting nothing yet; a `make` stopped by a kept input says its
    unchanged line (meeting nothing); a front-room `wait` says the vignette it drew (`engine.vignette`); a `choose` says its pick's lines, meeting nothing yet; a `terms` says the patron's
    answer to what was asked, meeting nothing; any other says nothing."""
    if isinstance(command, engine.Thread | engine.Unthread | engine.CallBack | engine.Burn):
        entry = next(o for o in before.ledger if o.visit == command.visit)
        reply = next(v for v in world.content.visits if v.id == command.visit).on_outcome[entry.outcome or ""]
        return [line_view(world.content, reply.line, after)], reply.meets
    if isinstance(command, engine.Wait):
        vignette = engine.vignette(before, world)
        return ([line_view(world.content, vignette.line, after)] if vignette is not None else []), None
    if isinstance(command, engine.Terms):
        term = engine.term_taken(after, world, command.visit)
        return ([line_view(world.content, term.line, after)] if term is not None else []), None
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
    promised = visit.on_outcome[owed.outcome].promised if owed is not None and owed.outcome is not None else ()
    return [line_view(world.content, x, after) for x in promised], None
