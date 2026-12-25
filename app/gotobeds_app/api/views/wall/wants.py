"""The wants on the ledger as the play routes show them (`engine/counter/wants.py`; docs/decisions/days.md, "A slot with
nothing more in it closes on a vignette, and the odd one is off"): each with its lines in the shop's voice and the
arrival it waits on until its goods have come."""

from typing import Literal

from pydantic import BaseModel

from .... import engine
from ....engine.content.model_days import Want
from ....engine.counter.wants import arrived, standing
from ...day_views import DayView, day_at
from ...line_views import LineView, line_view


class WantView(BaseModel):
    """Something the shop wants that a calendar event will bring or, with no event, that the shop already has the means
    for. Never owed: it never lapses and moves no trust, and it
    holds the slot while its recipe can be made now, until the slot is first ended with it open. `decline` naming
    `scene` turns it down; a `make` of `recipe` clears it. The note says `line`, then `under` when set, else the
    arrival `arrives` while `come` is false."""

    scene: str
    """The scene that put it on the ledger: what `decline` names to turn it down."""
    recipe: str
    line: LineView
    """What its note says first, in the shop's voice: what the shop needs while the goods are still to come (`come` is
    false), and that they have come once they have."""
    come: bool
    """The shop holds enough of every input of `recipe` the event brings (with no event, of every input): the arrival is
    no longer to come, so `arrives` is None and the note names no arrival."""
    under: LineView | None
    """The line under `line` once `come` is true: that `recipe` can be made now; that there is too little time left
    when `make_refused` is `not_enough_hours`; or, while it is known and the slot is one where `make` is refused by slot
    (the night), that it can be made in the morning. None otherwise."""
    make_hours: int
    """The hours a `make` of `recipe` takes now (they fall as it is made more often)."""
    make_refused: Literal["not_enough_hours", "slot_closed"] | None
    """Why a `make` of `recipe` would be refused now for the hours alone, the code the `make` command gives (the slot has
    fewer left than `make_hours`, or is shut): the note shows the hours it takes and the hours left in place of `under`.
    None when the make is accepted or something else refuses it."""
    decline: str | None
    """The label of the note's button that turns it down: what the player gives up. None when `who` is set."""
    who: str | None
    """The first name of the person the button lets go without it, which the client words as it does an owed visitor's.
    None when `decline` labels it."""
    event: str | None
    """The calendar event whose goods it waits on; None when it waits on no arrival."""
    event_name: str | None
    arrives: DayView | None
    """The day the event comes while its goods are still to come: today while it holds today, else the next day it
    begins. None once `come` is true, when the calendar has no later one, or when `event` is None."""


def _arrives(state: engine.State, world: engine.World, event: str | None) -> DayView | None:
    if event is None:
        return None
    here = any(e.id == event for e in world.calendar.facts(state.day).events)
    day = state.day if here else world.calendar.next_start(state.day, event)
    return None if day is None else day_at(state, world, day)


def _under(state: engine.State, world: engine.World, want: Want, come: bool, now: bool, later: bool, short: bool) -> LineView | None:
    line = want.now if now else want.short if short else want.later if come and later else None
    return None if line is None else line_view(world.content, line, state)


def wants_view(state: engine.State, world: engine.World) -> list[WantView]:
    """The standing wants; none once an ending is fixed, when no recipe is made and nothing can be turned down."""
    if engine.frozen(state):
        return []
    ready = {r.id for r in engine.makeable(state, world)}
    later = state.slot not in engine.COUNTER_SLOTS
    known = {r.id for r in engine.known_recipes(state, world)}
    recipes = {r.id: r for r in world.content.recipes}
    out: list[WantView] = []
    for scene, want in standing(state, world):
        come = arrived(state, world, want)
        recipe = recipes[want.recipe]
        refused = engine.refused_for_hours(state, world, recipe)
        out.append(WantView(scene=scene, recipe=want.recipe, come=come, make_hours=engine.hours_now(state, recipe), make_refused=refused,
                            line=line_view(world.content, want.come if come else want.line, state),
                            under=_under(state, world, want, come, want.recipe in ready, later and want.recipe in known, refused == "not_enough_hours"),
                            decline=want.decline, who=want.who, event=want.event, event_name=next((e.name for e in world.calendar.events if e.id == want.event), None),
                            arrives=None if come else _arrives(state, world, want.event)))
    return out
