"""The response models of the play routes, built from the engine's values. The page never shows a year, so none is
here. `feast`, `village_names` and `moon` mean the same on every model that has them."""

from pydantic import BaseModel

from .. import engine
from .back_room_views import CostsView, NightWorkView, RingView, TrustView, costs_view, night_work_view, trust_view, wall_view
from .counter_views import CounterView, LedgerView, counter_view, ledger_view
from .day_views import DayView, MarkView, day_view
from .line_views import LineView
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
    slot: str
    slot_closed: bool
    """The calendar closes this slot: it offers nothing, and only ending it is accepted."""
    hours_left: int
    counter: CounterView | None
    """The beat at the counter, or None when the slot's beats are all behind."""
    ledger: list[LedgerView]
    """The open commissions, in the order they opened."""
    stock: list[StockView]
    """What the shop holds, sorted by id."""
    recipes: list[RecipeView]
    """The recipes `make` accepts now, each with its hours, in content order; empty when none can be made."""
    wall: list[RingView]
    """The rings on the back-room wall, in the order they were hung."""
    night_work: list[NightWorkView]
    """The commissions owed a threading, in ledger order, each with its hours and years and whether it can be done now."""
    trust: list[TrustView]
    """Each patron's trust, in content order."""
    costs: CostsView
    you: YouView
    """A save with no name and no commands yet is waiting for its `name` command."""


class DueView(BaseModel):
    day: int
    kind: str
    ref: str


class WaitPreviewView(BaseModel):
    """What a `wait_for` command with this `target` would do, exactly."""

    target: str
    days: list[DayView]
    """Every day that passes, today through the day before `arrives`."""
    arrives: DayView
    due: list[DueView]
    """What falls due on `days`."""


class CommandResult(BaseModel):
    state: StateView
    passed: list[DayView]
    """The days the command passed, as `WaitPreviewView.days` for a `wait_for` and `EndSlotPreviewView.skipped` for an
    `end_slot` that makes a chapter skip; empty otherwise."""
    said: list[LineView]
    """What the command made someone say: a successful `serve`'s, `hand_over`'s or `thread`'s reply line, a `make`
    stopped by a kept input's unchanged line in the shop's voice, or an `end_slot`'s chapter skip line in the shop's
    voice; empty otherwise. The beat has left the counter by then, so this is
    the only place the page learns the reply."""
    meets: str | None
    """What the work that concluded a visit met (a `serve`, `hand_over` or `thread`): "real_problem", "request" or
    "neither"; None for any other command."""


def state_view(save_id: int, state: engine.State, world: engine.World) -> StateView:
    today = day_view(world.calendar.facts(state.day))
    return StateView(save_id=save_id, commands=state.turn, day=state.day, month=today.month,
                     day_of_month=today.day_of_month, weekday=today.weekday, feast=today.feast,
                     village_names=today.village_names, moon=today.moon, slot=state.slot.value,
                     slot_closed=state.slot.value in today.closed, hours_left=state.hours_left,
                     counter=counter_view(state, world), ledger=ledger_view(state, world),
                     stock=stock_view(state, world.content), recipes=recipes_view(state, world),
                     wall=wall_view(state, world), night_work=night_work_view(state, world), trust=trust_view(state, world),
                     costs=costs_view(state),
                     you=YouView(name=state.name, gender=state.gender, genders=list(engine.GENDERS), name_max=engine.NAME_MAX))


def preview_view(preview: engine.WaitPreview) -> WaitPreviewView:
    return WaitPreviewView(target=preview.target, days=[day_view(d) for d in preview.days],
                           arrives=day_view(preview.arrives),
                           due=[DueView(day=d.day, kind=d.kind, ref=d.ref) for d in preview.due])
