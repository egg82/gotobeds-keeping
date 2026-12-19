"""The counter and the ledger as the play routes show them, built from the engine's values and the world's content."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from ..engine.counter.news import opening_lines
from ..engine.marsh.written import item_fills, item_lines
from ..engine.standing.first_case import given, given_at
from .day_views import DayView, day_at
from .views.sources import NeedView, need_views
from .views.blank_list import BlankListView, blank_list_view
from .views.forms.daylight import DaylightView, daylight_view
from .views.wall.night_short import NightShortView, fits, night_short
from .views.wall.give_way import GiveWayView, give_way_view
from .views.exits import fills as exit_fills
from .views.items import CounterRemedyView, HoldingView, IngredientView, PersonView, holding_view, person
from .line_views import LineView, line_view
from .views.wall.remedy_from import RemedyFromView, remedy_from
from .views.terms import TermView, offered_terms


class TradeView(BaseModel):
    """What a trade visit offers and asks."""

    offers: list[IngredientView]
    wants: list[CounterRemedyView]
    """Counter remedies the villager takes for what they offer."""
    hours: int
    """Hours of the slot a `trade` command spends."""
    takeable: bool
    """A `trade` command would be accepted now: the shop holds one of `wants` and the slot has the hours. Never for a
    settling visit: it offers no choice."""
    settles: bool
    """The trade is made as the visitor goes (`next`), at no hours, whether or not the shop holds one of `wants`."""
    holdings: list[HoldingView]
    """Each of `offers`, then each of `wants`, with what the shop holds before and after."""


class PageView(BaseModel):
    """A villager's page in the account book: what they trade, and Ebba's labels for them in her hand."""

    villager: PersonView
    trades: str
    """What they trade in kind."""
    ebba: list[str]
    """Ebba's labels for them, in her hand; may be empty."""


class PickView(BaseModel):
    """One of an ask visit's picks, offered before the asking is finished."""

    pick: str
    """What a `choose` command names as `pick`."""
    name: str
    daylight: DaylightView | None
    """For a pick that performs a daylight form, its kind and case id (a bottle's is a calling case, for
    `GET /api/callings/{case_id}`): the page opens the form over the counter and performs it with a `daylight`
    command, never a `choose` (which refuses it). None for any other pick."""
    blanks: int | None
    """For a pick that promises the drink from Lettice's second cup (its reply `promises` `forget_ebba`): the jar labels the
    drink blanks, every recipe's, paid at the ending if her way's ending comes (`engine/endings/after.py`). None otherwise."""
    needs: list[NeedView]
    """The herb-bed plants taking the pick on spends (`engine.binds_of`): a smoke's bundle, bound as it is performed, or the
    bundle of a forgetting it owes, burnt at night; each with what the shop lacks now. Empty for any other pick."""


class OwingView(BaseModel):
    """What the shop owes someone at the counter, and where it stands."""

    visit: str
    """The commission's visit id: what a `set_aside` command names as `visit`."""
    remedy: CounterRemedyView
    set_aside: bool
    """One is set aside for them: they take it as this beat goes (`next`), with nothing to press."""
    asidable: bool
    """A `set_aside` command naming `visit` would be accepted now: none is set aside and the shelf holds one. The wall
    note offers it; letting them go without it is the counter's choice."""
    last_chance: bool
    """The commission falls due today; with nothing set aside by tonight it lapses. The row says they go without it, never that
    it is not ready."""


class CounterView(BaseModel):
    """The beat at the counter: a visit or a scene, and what to show of it now."""

    beat: str
    """The visit or scene id: what `serve` and `trade` name as `visit` for a visit."""
    kind: Literal["diagnosis", "trade", "ask", "scene"]
    who: list[PersonView]
    """Who is there: the visit's villager, or a scene's cast."""
    lines: list[LineView]
    """The lines to show now, in order: the arrival of each of `who` the save has not met at the counter before, then a
    diagnosis visit's opening then request, a trade's or ask's opening, a scene's lines; while a visit's terms are asked,
    the lines that promised its work (the command that promised it said them too)."""
    case: str | None
    """A diagnosis visit's case id, for `GET /api/cases/{case_id}`; None for any other beat."""
    guided: bool | None
    """A diagnosis visit's `guided` flag (its request links to the table); None for any other beat."""
    trade: TradeView | None
    """A trade visit's offer; None for any other beat."""
    picks: list[PickView] | None
    """An ask visit's picks, in order, each taken by a `choose` command; None for any other beat, and once one is taken."""
    guides_make: str | None
    """A scene's recipe id whose making the page guides while the scene is here and the recipe is in `recipes` (making's
    guided First); None for any other beat."""
    terms: list[TermView] | None
    """While the visit here has promised night work and its terms are being asked: what may be asked for it, each taken
    by a `terms` command (the visit stays until one is, or it is let go, which asks nothing); None otherwise."""
    night_short: NightShortView | None
    """Set when this visit's work can be a night's, tonight is the last open night before it falls due, and tonight's hours
    can't fit it: a `serve` whose outcome owes it is refused `night_too_short`, and `picks` leaves out every pick that
    owes it. None otherwise, and whenever `sealed_until` is set."""
    sealed_until: DayView | None
    """Set when this visit's work can be a night's and the Assessor's seal leaves no open night before it falls due:
    the first open night. A `serve` whose outcome owes night work is then refused `back_room_sealed`, and `picks` leaves
    out every pick that owes it. None otherwise."""
    declinable: bool
    """A `decline` command naming `beat` would be accepted now: the visit offers work and none is promised yet. False on
    a guided First's diagnosis visit, where only the guided action is offered (the engine would still accept it)."""
    deferrable: bool
    """A diagnosis visit may be let go for later (`next`), its commission staying on the wall: True for a diagnosis visit
    with a due day that is not a guided First; False for the guided one, where only the guided action is offered, for an
    ordinary customer, whom nothing keeps (letting them go is a plain `next`), and for any other beat."""
    blank_list: BlankListView | None
    """Ebba's list as her notes show it, the names in the shopkeeper's hand, for a scene that shows it beside its lines
    (the marsh ending's last); None for any other beat."""
    owing: OwingView | None
    """A remedy the shop owes one of `who` from a commission on the ledger, made or not yet; None when nothing is owed."""
    ask_open: bool
    """The visitor here can be asked for something now: a forage sourcing comes with them at the counter and `source` would
    accept it (`engine.sourceable`). False once it is asked, or when nothing in the shop can pay for it. A scene with an ask
    open holds a decision, so the page offers letting the visitor go in place of "Go on"."""
    serve_hours: int
    """The hours a `serve` of this visit takes: an ordinary customer's remedy is made up on the spot (the page shows
    "Takes 1 h" before the commit); for an ask visit with a daylight pick, the hours its `daylight` command takes; 0 when
    serving is free, and for any other beat."""
    serve_refused: Literal["not_enough_hours", "slot_closed"] | None
    """Why a `serve` (or a daylight pick's `daylight`) of this visit would be refused for its hours now (the slot has fewer left, or is shut), so the page
    stands its serve down beside letting the visitor go; None when the hours allow it or it takes none."""
    give_way: GiveWayView | None
    """For a diagnosis visit whose remedies let a ring give way or release it: what each costs, and whether to teach the
    choice; None for any other beat."""
    remedy_from: list[RemedyFromView]
    """For a diagnosis visit, where each of its case's remedies comes from, in the case's order, for the page to show
    once that remedy is picked and before the commit, never on the options themselves (marking them would name the
    answer; docs/decisions/principles.md, "Choices are open sets"). A remedy with neither source is left out. Empty for
    any other beat."""


def accepted(state: engine.State, command: engine.Command, world: engine.World) -> bool:
    try:
        engine.apply(state, command, world)
    except engine.Refused:
        return False
    return True


def _serve_refused(state: engine.State, world: engine.World, hours: int) -> Literal["not_enough_hours", "slot_closed"] | None:
    """The refusal `spend` gives `hours` now, or None (or when `hours` is 0)."""
    if hours == 0:
        return None
    try:
        engine.spend(state, world, hours)
    except engine.Refused as refused:
        return "slot_closed" if refused.reason == "slot_closed" else "not_enough_hours"
    return None


def trade_view(state: engine.State, world: engine.World, visit: engine.Visit) -> TradeView:
    ingredients = {i.id: i for i in world.content.ingredients}
    remedies = {r.id: r for r in world.content.remedies}
    takeable = not visit.settles and accepted(state, engine.Trade(visit.id), world)
    after = engine.settle_trade(state, visit) if visit.settles else engine.apply(state, engine.Trade(visit.id), world) if takeable else state
    return TradeView(offers=[IngredientView(id=i, name=ingredients[i].name, icon=ingredients[i].icon) for i in visit.offers],
                     wants=[CounterRemedyView(id=r, name=remedies[r].name) for r in visit.wants],
                     hours=0 if visit.settles else engine.TRADE_HOURS, takeable=takeable, settles=visit.settles,
                     holdings=[*(holding_view(state, after, world, i, "ingredient") for i in visit.offers),
                               *(holding_view(state, after, world, r, "remedy") for r in visit.wants)])


def _owing(state: engine.State, world: engine.World, beat: str, who: tuple[str, ...]) -> OwingView | None:
    visits = {v.id: v for v in world.content.visits}
    for entry in state.ledger:
        owed = engine.owed(state, entry.visit)
        if entry.visit == beat or visits[entry.visit].villager not in who or owed is None or owed.owes is None:
            continue
        remedy = next(r for r in world.content.remedies if r.id == owed.owes)
        return OwingView(visit=entry.visit, remedy=CounterRemedyView(id=remedy.id, name=remedy.name), set_aside=entry.set_aside,
                         asidable=accepted(state, engine.SetAside(entry.visit), world), last_chance=entry.due <= state.day)
    return None


def _ask_open(state: engine.State, world: engine.World) -> bool:
    return any(s.supply.kind == "forage" for s in engine.sourceable(state, world))


def returned_fills(state: engine.State, world: engine.World) -> dict[str, str] | None:
    """What a scene's spans are filled with once a return scene was shown (`State.returned`): the name that villager is called."""
    if state.returned is None:
        return None
    return {"visitor": engine.called_name(world.content, state.returned[1])}


def _call_back_fills(state: engine.State, world: engine.World, beat: str) -> dict[str, str]:
    """What a call-back scene's spans are filled with: the visitor, the remedy they come back for and the day it fell due."""
    owner = world.content.returning.get(beat)
    return {} if owner is None else exit_fills(state, world, world.content.visit_by_id[owner])


def _given(state: engine.State, world: engine.World, villager: str) -> dict[str, str] | None:
    """What a `given` span says at `villager`'s visit: what they were given at their first case of the season."""
    name = given(state, world, villager)
    return None if name is None else {"given": name}


def _scene_given(state: engine.State, world: engine.World, scene: engine.Scene) -> dict[str, str]:
    """What a `given` span says in a scene: what was given at the visit its `when` is keyed on; a scene no visit brings
    says nothing to fill it, and the content check refuses one that carries a `given` line."""
    name = None if scene.when is None or scene.when.beat is None else given_at(state, world, scene.when.beat)
    return {} if name is None else {"given": name}


def _needs(state: engine.State, world: engine.World, visit: engine.Visit, outcome: str) -> list[NeedView]:
    reply = visit.on_outcome.get(outcome)
    return [] if reply is None else need_views(state, world, engine.counted(engine.binds_of(world, reply)))


def counter_view(state: engine.State, world: engine.World) -> CounterView | None:
    beat = engine.counter(state, world)
    if beat is None:
        return None
    content = world.content
    visit = next((v for v in content.visits if v.id == beat), None)
    if visit is None:
        scene = next(s for s in content.scenes if s.id == beat)
        fills = {**(returned_fills(state, world) or {}), **_call_back_fills(state, world, beat), **item_fills(state, world, scene.id, True),
                 **_scene_given(state, world, scene)}
        own = item_lines(state, world, scene.id, engine.scene_lines(state, world, scene.lines), True)
        return CounterView(beat=beat, kind="scene", who=[person(content, c) for c in scene.cast],
                           lines=[line_view(content, ln, state, fills) for ln in (*engine.arriving(state, content, scene.cast, own), *own)],
                           case=None, guided=None, trade=None,
                           picks=None, guides_make=scene.guides_make, terms=None, sealed_until=None, night_short=None, declinable=False, deferrable=False, serve_hours=0, serve_refused=None,
                           give_way=None, remedy_from=[],
                           owing=_owing(state, world, beat, scene.cast),
                           ask_open=_ask_open(state, world),
                           blank_list=blank_list_view(state, world, True) if scene.shows_list else None)
    diagnosis = visit.kind == "diagnosis"
    guided = diagnosis and visit.guided
    asking = engine.asking_terms(state, visit.id)
    own = (*opening_lines(state, world, visit), *(engine.request_lines(state, world, visit) if diagnosis else ()))
    ids = (*engine.arriving(state, content, (visit.villager,), own), *own)
    shut = _sealed_until(state, world, visit)
    if asking is not None:
        ids = _promising(visit, asking.outcome or "")
    picks = [PickView(pick=p.outcome, name=p.name, daylight=daylight_view(state, world, visit, p.outcome), blanks=_blanks(content, visit, p.outcome),
                      needs=_needs(state, world, visit, p.outcome)) for p in visit.picks
             if (shut is None or not _night(visit.on_outcome.get(p.outcome))) and fits(state, world, visit, visit.on_outcome.get(p.outcome))
             ] if visit.kind == "ask" and asking is None else None
    trade = trade_view(state, world, visit) if visit.kind == "trade" else None
    kind: Literal["diagnosis", "trade", "ask"] = "diagnosis" if diagnosis else "ask" if visit.kind == "ask" else "trade"
    return CounterView(beat=beat, kind=kind, who=[person(content, visit.villager)],
                       lines=[line_view(content, ln, state, _given(state, world, visit.villager)) for ln in ids],
                       case=visit.case if diagnosis else None,
                       guided=visit.guided if diagnosis else None, trade=trade, picks=picks,
                       guides_make=None, terms=offered_terms(state, world, visit.id), sealed_until=shut,
                       night_short=night_short(state, world, visit),
                       declinable=not guided and accepted(state, engine.Decline(visit.id), world), deferrable=diagnosis and not guided and visit.due_in_days is not None,
                       serve_hours=(hours := engine.serve_hours(world, visit.id) if diagnosis
                                    else engine.SERVE_HOURS if visit.kind == "ask" and engine.daylight_pick(visit) else 0),
                       serve_refused=_serve_refused(state, world, hours), give_way=give_way_view(state, world, visit),
                       remedy_from=remedy_from(state, world, visit),
                       blank_list=None,
                       owing=_owing(state, world, beat, (visit.villager,)), ask_open=_ask_open(state, world))


def _blanks(content: engine.Content, visit: engine.Visit, outcome: str) -> int | None:
    reply = visit.on_outcome.get(outcome)
    return len(content.recipes) if reply is not None and reply.promises == "forget_ebba" else None


def _night(reply: engine.Reply | None) -> bool:
    return reply is not None and reply.at_night


def _sealed_until(state: engine.State, world: engine.World, visit: engine.Visit) -> DayView | None:
    if not any(_night(r) for r in visit.on_outcome.values()) or engine.night_open(state, world, engine.due_of(state, world, visit)):
        return None
    until = engine.sealed_until(state, world, state.day) or state.day
    return day_at(state, world, until)


def _promising(visit: engine.Visit, outcome: str) -> tuple[str, ...]:
    """The lines that promised `visit` its night work: the pick's lines for an ask, else the reply's `promised` lines."""
    if visit.kind == "ask":
        return next(p.lines for p in visit.picks if p.outcome == outcome)
    return visit.on_outcome[outcome].promised
