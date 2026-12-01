"""The time previews as the play routes show them: what ending a slot lets go, and what a wait could aim at. Built from
the engine's `preview_end_slot` and `waitable`; the page draws them and knows no rule of its own."""

from typing import Literal

from pydantic import BaseModel

from .. import engine
from .back_room_views import RingView, ring_view
from .counter_views import LedgerView, PersonView, ledger_entry, person
from .day_views import DayView, day_view
from .line_views import LineView, line_view, passing_lines
from .play_views import WaitPreviewView, preview_view


class AheadView(BaseModel):
    """A beat still ahead in the slot, and what letting it go does."""

    beat: str
    kind: Literal["diagnosis", "trade", "scene"]
    effect: Literal["commission", "leaves", "unseen", "asks_nothing"]
    """"commission": it goes onto the ledger, due on `due`; "leaves": the villager goes; "unseen": the scene goes unseen;
    "asks_nothing": the villager goes with their terms unasked, so the work is owed for nothing."""
    who: list[PersonView]
    """The visit's villager, or a scene's cast."""
    due: DayView | None
    """The last day the commission may be served; None unless `effect` is "commission"."""


class EndSlotPreviewView(BaseModel):
    """What an `end_slot` command would do, exactly."""

    ahead: list[AheadView]
    """Every beat still ahead in the slot, in the order they go."""
    hours_unspent: int
    next_slot: Literal["morning", "afternoon", "night"]
    """The slot play lands in: the next one, or a later one when the slots between are empty and pass on their own."""
    arrives: DayView
    """The day play lands on: today, or the next day after a night, or the next played day when a skip follows."""
    lapses: list[LedgerView]
    """The commissions that resolve to nothing as each new day begins on the way, ledger ones and those `ahead` opens
    alike; empty when play lands today."""
    gives_way: list[RingView]
    """The rings on the wall that give way unrenewed as a new day begins on the way, as the wall shows them now; empty
    when play lands today."""
    skipped: list[DayView]
    """The days passed without play, the day after today through the day before `arrives`; empty when play lands today
    or tomorrow. The game passes days only with nothing left open."""
    skip_line: LineView | None
    """The line in the shop's voice the days end on when they follow an arc's end; None otherwise (the page then ends
    them on its own line)."""
    passing: list[LineView]
    """The lines of the scenes that ride along on played days and go unseen as `skipped` passes (Ebba at the back step)."""


class WaitableView(BaseModel):
    """A feast or event a `wait_for` could name."""

    id: str
    name: str
    kind: Literal["feast", "event"]
    preview: WaitPreviewView | None
    """What `wait_for` this id would do; None when the rules refuse it, and `refused` says why."""
    refused: str | None
    """The refusal code (`no_such_day`, `played_day_between`, `lands_empty`); None when `preview` is there."""


class WaitablesView(BaseModel):
    items: list[WaitableView]
    """Every feast, then every event, in the calendar's order."""


def _who(world: engine.World, beat: str) -> list[PersonView]:
    visit = next((v for v in world.content.visits if v.id == beat), None)
    cast = [visit.villager] if visit is not None else next(s.cast for s in world.content.scenes if s.id == beat)
    return [person(world.content, c) for c in cast]


def _ahead(one: engine.Ahead, world: engine.World) -> AheadView:
    due = None if one.due is None else day_view(world.calendar.facts(one.due))
    return AheadView(beat=one.beat, kind=one.kind, effect=one.effect, who=_who(world, one.beat), due=due)


def _lapse(due: engine.Due, state: engine.State, world: engine.World) -> LedgerView:
    """A commission that resolves to nothing, as the ledger shows an open one; it may be one the slot's beats open."""
    return ledger_entry(state, world, due.ref, due.day)


def _giving(due: engine.Due, state: engine.State, world: engine.World) -> RingView:
    return ring_view(state, world, next(h for h in state.wall if h.ring == due.ref))


def end_slot_view(state: engine.State, world: engine.World) -> EndSlotPreviewView:
    preview = engine.preview_end_slot(state, world)
    line = None if preview.skip_line is None else line_view(world.content, preview.skip_line, state)
    return EndSlotPreviewView(ahead=[_ahead(a, world) for a in preview.ahead], hours_unspent=preview.hours_unspent,
                              next_slot=preview.next_slot.value, arrives=day_view(preview.arrives),
                              lapses=[_lapse(d, state, world) for d in preview.lapses if d.kind == "commission"],
                              gives_way=[_giving(d, state, world) for d in preview.lapses if d.kind == "ring"],
                              skipped=[day_view(d) for d in preview.skipped], skip_line=line,
                              passing=passing_lines(world.content, preview.passing, state))


def passing(before: engine.State, command: engine.Command, world: engine.World) -> tuple[list[DayView], list[LineView]]:
    """The days a command passes and the shop's line on them, from the preview it takes its result from: a `wait_for`'s
    days, or the days an `end_slot` skips and an arc's line; nothing for any other command or an end of slot with no skip."""
    if isinstance(command, engine.WaitFor):
        return [day_view(d) for d in engine.preview_wait(before, world, command.target).days], []
    if not isinstance(command, engine.EndSlot):
        return [], []
    preview = engine.preview_end_slot(before, world)
    line = [] if preview.skip_line is None else [line_view(world.content, preview.skip_line, before)]
    return [day_view(d) for d in preview.skipped], line


def waitables_view(state: engine.State, world: engine.World) -> WaitablesView:
    return WaitablesView(items=[WaitableView(id=w.id, name=w.name, kind=w.kind, refused=w.refused,
                                             preview=None if w.preview is None else preview_view(w.preview, state, world))
                                for w in engine.waitable(state, world)])
