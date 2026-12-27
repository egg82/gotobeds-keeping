"""The response models of the play routes, built from the engine's values. The page never shows a year, so none is
here. `feast`, `village_names` and `moon` mean the same on every model that has them."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from ..engine.room.dressing import dressing
from .views.sourcing import SourcingView, sourcing_view
from .views.bottle import CallWorkView, call_work_view
from .views.forgetting import ForgetWorkView, forget_work_view
from .back_room_views import NightWorkView, ReleaseWorkView, RingView, StayUpView, night_work_view, release_work_view, stay_up_view, wall_view
from .views.costs.costs import CostsView, TrustView, costs_view, trust_view
from .counter_views import CounterView, counter_view
from .views.wall.lapsed import LapsedNoteView, lapsed_view
from .views.wall.ledger import LedgerView, ledger_view
from .day_views import DayView, MarkView, day_at, day_shown
from .line_views import LineView, line_view, passing_lines
from .place.views import PlaceView
from .views.assessor import AssessorView, assessor_view
from .views.end_slot import EndLandsView, end_lands_view
from .views.days.week import WeekDayView, cart_line, coming_line, week_view
from .views.front import ShelfView, shelves_view
from .views.introductions import IntroductionsView, introductions_view
from .views.wall.wants import WantView, wants_view
from .views.marsh import ChalkView, chalk_view
from .stock_views import RecipeView, StockView, recipes_view, stock_view


class YouView(BaseModel):
    """The player as the save knows them, and what a `name` command accepts."""

    name: str | None
    """The player's own name, or None before the save's first command has named them."""
    gender: str | None
    """"she", "he" or "they"; None with `name`."""
    genders: list[str]
    """Every gender a `name` command accepts, in the order to offer them."""
    name_max: int
    """The most characters a name may have."""
class DueView(BaseModel):
    day: int
    """A commission's due day, or the last day a ring holds."""
    kind: Literal["commission", "ring"]
    """"commission": `ref` is the visit id, and it lapses as the day after `day` begins; "ring": `ref` is a `wall` ring
    id, and it gives way unrenewed as the day after `day` begins."""
    ref: str


class WaitPreviewView(BaseModel):
    """What a `wait_for` command with this `target` would do, exactly."""

    target: str
    days: list[DayView]
    """Every day that passes, today through the day before `arrives`; none for a wait that lands later today."""
    arrives: DayView
    slot: Literal["morning", "afternoon", "night"]
    """The slot it lands on, on `arrives`: a later day's morning, or today's afternoon when the event's goods come then."""
    due: list[DueView]
    """What falls due on `days`."""
    passing: list[LineView]
    """The short lines for what rides along on played days and goes unseen as `days` pass (Ebba at the back step)."""


class OfferedWaitView(BaseModel):
    """The wait the settled counter offers: the event, by name, and what waiting for it would do."""

    id: str
    name: str
    preview: WaitPreviewView


class OpeningView(BaseModel):
    """What a new game shows before its first morning: the account book open on the counter, where the player signs
    their name (the `name` command), then the opening's lines in the shop's voice. Content may leave all of it empty;
    the signing is always there."""

    ebba: list[str]
    """Ebba's last entries, in her hand on the ledger's left page; empty when content has no opening."""
    news_from: int
    """The index in `lines` from which the ledger shows the unwritten dates and the label, as the news."""
    unwritten: list[str]
    """The dated lines after Ebba's last entry, with nothing written beside them (the day she went, then the days
    after). Empty when content has no opening."""
    lines: list[LineView]
    """Read one at a time after the player has signed, each naming the picture behind it; empty when content has no
    opening."""
    label: str | None
    """One of Ebba's jar labels, shown with the last of `lines`; None when content has no opening."""
    skippable: bool
    """This account has made a save before this one, so the page may offer to go straight to signing and past the
    lines."""


class EndCardView(BaseModel):
    """The ending's card, once its last scene has gone: play has stopped, and every command is refused `game_over`."""

    title: str
    """The ending's name."""
    line: LineView
    """What the ending was, a plain record in the past tense."""


class StateView(BaseModel):
    save_id: int
    commands: int
    """The log's length: what the next command passes as `after`."""
    day: int
    month: int
    day_of_month: int
    weekday: str
    """Lower-case English name, "monday" to "sunday". The page never shows a year."""
    feast: MarkView | None
    village_names: list[str]
    moon: str | None
    season: str | None
    """The calendar's season id for today (`DayView.season`)."""
    weather: str | None
    """The calendar's weather id for today (`DayView.weather`); None for an ordinary day."""
    slot: str
    slot_closed: bool
    """The calendar closes this slot: it offers nothing, and only ending it is accepted."""
    hours_left: int
    counter: CounterView | None
    """The beat at the counter, or None when the slot's beats are all behind."""
    ledger: list[LedgerView]
    """The open commissions, in the order they opened."""
    lapsed: list[LapsedNoteView]
    """The ordinary customers' promises that lapsed whose note is still up, in the order they lapsed."""
    wants: list[WantView]
    """The wants on the ledger, in the order put up; never owed, so they hold no slot."""
    stock: list[StockView]
    """What the shop holds, sorted by id."""
    recipes: list[RecipeView]
    """The recipes `make` accepts now, and those it refuses for the hours alone (`refused`), each with its hours, in
    content order; empty when there are none."""
    sourcing: list[SourcingView]
    """The afternoon's ways of bringing stock in whose supply comes today, in content order, each with its hours, what it
    brings and takes, and whether `source` accepts it now; empty outside the afternoon."""
    wall: list[RingView]
    """The rings on the back-room wall, in the order they were hung."""
    night_work: list[NightWorkView]
    """The commissions owed a threading, in ledger order, each with its hours and years and whether it can be done now."""
    release_work: list[ReleaseWorkView]
    """The commissions owed a releasing, in ledger order, each with its hours, the morning it sleeps through and who comes
    later for it, and whether it can be done now."""
    call_work: list[CallWorkView]
    """The commissions owed a calling back, in ledger order, each with its hours and years and whether it can be done
    now."""
    forget_work: list[ForgetWorkView]
    """The commissions owed a forgetting, in ledger order, each with its hours, the fewest memories it costs and the
    labels memories spent would blank, and whether it can be done now."""
    stay_up: StayUpView | None
    """Staying up the night, with what it buys and costs; present at night only."""
    night_taken_by: engine.NightTaker | None
    """The working that last took tonight's hours, which is why a card left over reads `not_enough_hours`; None while none is done."""
    trust: list[TrustView]
    """Each patron's trust, in content order."""
    costs: CostsView
    chalk: ChalkView | None
    """The water mark on the church door; None when the calendar has no water."""
    dressing: dict[str, str | None]
    """The piece standing in each of the room's places now, by place id (`"corner.chair"`: `"chair_back"`), None where the
    story has left it empty; every place the content dresses is here. Which art an id draws is the page's."""
    figures: list[int]
    """The causeway posts the window shows a still figure at now, counted from the shop outward (1 is just across the
    yard); empty when it shows none: in fog, at night, or while one stands at the back step, out of the window's sight."""
    assessor: AssessorView | None
    """The Assessor who reads that door; None when the content has none or the calendar no water."""
    you: YouView
    """A save with no name and no commands yet is waiting for its `name` command."""
    opening: OpeningView | None
    """Present while the save waits for its `name` command and through the command that signs it, whose lines are read
    after signing (a reload mid-lines draws them again); None from the next command on."""
    slot_done: bool
    """The slot holds nothing more: nobody at the counter or still to come, nothing to do that anything open is owed
    (making ahead never holds a slot), and no introduction step pending but the one about the slot passing. The page
    shows `closing` as the slot's last line, and its next "Go on" sends `end_slot`."""
    closing: LineView | None
    """The line a done front-room slot closes on: the `aftermath` line of a beat it played, or else the vignette its
    `end_slot` draws; None when the slot is not done, at night, or with neither in content."""
    offered_wait: OfferedWaitView | None
    """The wait the settled counter offers (`wait_for` with this `id`): work is open but blocked on an arrival
    (`engine/supply/blocked.py`); None with someone at the counter, nothing open or nothing blocked."""
    end_lands: EndLandsView
    """Where `end_slot` would land from here, whatever the slot holds."""
    week: list[WeekDayView]
    """The week strip: the seven days from today, today first, each played or passing as the End control plays out."""
    week_cart: str | None
    """The line under the strip: "Next cart, Friday: salt, spirits." or, on a cart day, "Josiah's cart today: salt, spirits.";
    None when no cart comes in the days the calendar shows. Not shown on the plaque."""
    week_coming: str | None
    """The day label's last line, under the Assessor's news, that sees the last day for work coming ("Martinmas, Wednesday
    11 November: ..."), from the content's `endings.coming.days` before that day through it; None at any other time, once
    an ending is fixed, or once the walk is certain."""
    shelves: list[ShelfView]
    """The front room's arranging shelves, in content order; none once an ending is fixed."""
    introductions: IntroductionsView
    ending_fixed: bool
    """An ending is fixed (`engine.frozen`): nothing can be sourced, made or served any more, though play goes on through its
    scenes. `end_card` comes only once play is over, later; neither says which ending."""
    end_card: EndCardView | None
    """Present once play is over (the ending's closing slot is done): the page shows it in place of the room's controls,
    and `slot_done` is false, so no "Go on" sends a command the engine refuses. None before."""


class CommandResult(BaseModel):
    state: StateView
    passed: list[DayView]
    """The days the command passed, as `WaitPreviewView.days` for a `wait_for` and `EndSlotPreviewView.skipped` for an
    `end_slot` that skips days; empty otherwise."""
    said: list[LineView]
    """What the command made someone say: a successful `serve`'s, `hand_over`'s, `thread`'s, `unthread`'s or `call_back`'s reply line,
    the reply line of each remedy set aside that a `next` saw its villager take (then their exit), a
    `terms`'s answer from the patron, a `make`
    stopped by a kept input's unchanged line in the shop's voice, or an `end_slot`'s skip line after an arc's end in the
    shop's voice; empty otherwise. The beat has left the counter by then, so this is
    the only place the page learns the reply."""
    place: PlaceView
    """Where the player reads from now: a new reading of `said` at its first line, or the one the command found."""
    meets: str | None
    """What the work that concluded a visit met (a `serve`, `hand_over`, `thread`, `unthread` or `call_back`, or a `next`
    that saw a remedy set aside taken): "real_problem", "request" or
    "neither"; None for any other command."""


def opening_view(state: engine.State, content: engine.Content, later_save: bool) -> OpeningView | None:
    if (state.turn, state.name is None) not in ((0, True), (1, False)):
        return None
    opening = content.book.opening
    if opening is None:
        return OpeningView(ebba=[], news_from=0, unwritten=[], lines=[], label=None, skippable=later_save)
    scene = next(s for s in content.scenes if s.id == opening.scene)
    return OpeningView(ebba=[e.line for e in opening.ebba], news_from=scene.lines.index(opening.news),
                       unwritten=list(opening.unwritten), lines=[line_view(content, ln, state) for ln in scene.lines],
                       label=opening.label, skippable=later_save)


def state_view(save_id: int, state: engine.State, world: engine.World, later_save: bool = False) -> StateView:
    """`later_save`: the account made a save before this one (its number is above 1)."""
    today = day_at(state, world, state.day)
    ended = engine.card_line(state, world)
    card = None if ended is None else EndCardView(title=ended[0], line=line_view(world.content, ended[1], state))
    return StateView(save_id=save_id, commands=state.turn, day=state.day, month=today.month,
                     day_of_month=today.day_of_month, weekday=today.weekday, feast=today.feast,
                     village_names=today.village_names, moon=today.moon, season=today.season, weather=today.weather,
                     slot=state.slot.value,
                     slot_closed=state.slot.value in today.closed, hours_left=state.hours_left,
                     counter=counter_view(state, world), ledger=ledger_view(state, world), lapsed=lapsed_view(state, world), wants=wants_view(state, world),
                     stock=stock_view(state, world.content), recipes=recipes_view(state, world),
                     sourcing=sourcing_view(state, world),
                     wall=wall_view(state, world), night_work=night_work_view(state, world),
                     release_work=release_work_view(state, world), call_work=call_work_view(state, world),
                     forget_work=forget_work_view(state, world), stay_up=stay_up_view(state, world),
                     night_taken_by=engine.night_taken_by(state),
                     trust=trust_view(state, world),
                     costs=costs_view(state, world), chalk=chalk_view(state, world),
                     dressing=dressing(state, world), figures=list(engine.seen_posts(state, world)), assessor=assessor_view(state, world),
                     you=YouView(name=state.name, gender=state.gender, genders=list(engine.GENDERS), name_max=engine.NAME_MAX),
                     opening=opening_view(state, world.content, later_save),
                     slot_done=engine.slot_done(state, world) and card is None, closing=None if card else closing_line(state, world),
                     offered_wait=offered_wait(state, world), end_lands=end_lands_view(state, world), week=week_view(state, world), week_cart=cart_line(state, world), week_coming=coming_line(state, world), shelves=shelves_view(state, world.content),
                     introductions=introductions_view(state, world), ending_fixed=engine.frozen(state), end_card=card)


def closing_line(state: engine.State, world: engine.World) -> LineView | None:
    line = engine.closing_line(state, world)
    return None if line is None else line_view(world.content, line, state)


def offered_wait(state: engine.State, world: engine.World) -> OfferedWaitView | None:
    wait = engine.blocked_wait(state, world)
    if wait is None or wait.preview is None:
        return None
    return OfferedWaitView(id=wait.id, name=wait.name, preview=preview_view(wait.preview, state, world))


def preview_view(preview: engine.WaitPreview, state: engine.State, world: engine.World) -> WaitPreviewView:
    return WaitPreviewView(target=preview.target, days=[day_shown(state, world, d) for d in preview.days],
                           arrives=day_shown(state, world, preview.arrives), slot=preview.slot.value,
                           due=[DueView(day=d.day, kind=d.kind, ref=d.ref) for d in preview.due],
                           passing=passing_lines(world.content, preview.passing, state))
