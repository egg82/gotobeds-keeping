"""The response models of the play routes, built from the engine's values. The page never shows a year, so none is
here. `feast`, `village_names` and `moon` mean the same on every model that has them."""

from pydantic import BaseModel

from .. import engine


class MarkView(BaseModel):
    id: str
    name: str
    hour: int | None
    """The hour of day (0-23) it happens at, when it has one."""


class DayView(BaseModel):
    """One day of the calendar, as a wait shows the days it passes."""

    day: int
    month: int
    day_of_month: int
    weekday: str
    """Lower-case English name, "monday" to "sunday"."""
    feast: MarkView | None
    village_names: list[str]
    moon: str | None
    """"new", "waxing_crescent", "first_quarter", "waxing_gibbous", "full", "waning_gibbous", "last_quarter" or
    "waning_crescent"; None where the moon is unknown (never guessed)."""
    events: list[MarkView]
    closed: list[str]
    """Slots the calendar closes that day: "morning", "afternoon", "night"."""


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
    """The days the command passed, as `WaitPreviewView.days` for a `wait_for`; empty for any other command."""


def mark(m: engine.Mark | None) -> MarkView | None:
    return None if m is None else MarkView(id=m.id, name=m.name, hour=m.hour)


def day_view(facts: engine.DayFacts) -> DayView:
    return DayView(day=facts.day, month=facts.month, day_of_month=facts.day_of_month, weekday=facts.weekday,
                   feast=mark(facts.feast), village_names=list(facts.village_names),
                   moon=None if facts.moon is None else facts.moon.value,
                   events=[MarkView(id=e.id, name=e.name, hour=e.hour) for e in facts.events],
                   closed=[s.value for s in facts.closed])


def state_view(save_id: int, state: engine.State, calendar: engine.Calendar) -> StateView:
    today = day_view(calendar.facts(state.day))
    return StateView(save_id=save_id, commands=state.turn, day=state.day, month=today.month,
                     day_of_month=today.day_of_month, weekday=today.weekday, feast=today.feast,
                     village_names=today.village_names, moon=today.moon, slot=state.slot.value,
                     slot_closed=state.slot.value in today.closed, hours_left=state.hours_left)


def preview_view(preview: engine.WaitPreview) -> WaitPreviewView:
    return WaitPreviewView(target=preview.target, days=[day_view(d) for d in preview.days],
                           arrives=day_view(preview.arrives),
                           due=[DueView(day=d.day, kind=d.kind, ref=d.ref) for d in preview.due])
