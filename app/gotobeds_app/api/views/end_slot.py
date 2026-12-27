"""What ending a slot lets go, as the play routes show it (`GET end-slot-preview`): built
from the engine's `preview_end_slot`; the page draws it and knows no rule of its own."""

from typing import Literal

from pydantic import BaseModel

from ... import engine
from ...engine.counter.lapsing.due_today import DueToday, due_today
from ..back_room_views import RingView, ring_view
from ..counter_views import CounterRemedyView, PersonView, person
from .wall.carts import unbought_last
from .wall.ledger import LedgerView, ledger_entry
from ..day_views import DayView, day_at, day_shown
from ..line_views import LineView, line_view, passing_lines
from .lots.cart import unbought_line
from .days.passed import days_passed_line


class AheadView(BaseModel):
    """A beat still ahead in the slot, and what letting it go does."""

    beat: str
    kind: Literal["diagnosis", "trade", "scene"]
    effect: Literal["commission", "leaves", "settles", "unseen", "asks_nothing"]
    """"commission": it goes onto the ledger, due on `due`; "leaves": the villager goes; "settles": the villager goes and
    the trade they come for is made as they do; "unseen": the scene goes unseen;
    "asks_nothing": the villager goes with their terms unasked, so the work is owed for nothing."""
    who: list[PersonView]
    """The visit's villager, or a scene's cast."""
    due: DayView | None
    """The last day the commission may be served; None unless `effect` is "commission"."""
    takes: list[CounterRemedyView]
    """Each remedy that goes as the beat does, in ledger order: one set aside that the villager takes, then one a scene
    collects; empty for most beats."""


class StayView(BaseModel):
    """A commission that lapses as the day turns while the villager leaves its object with the shop, or that object going."""

    visit: str
    villager: PersonView
    ring: str
    """The name of the ring the object is for, as the wall names it."""
    until: DayView
    """The last night it can still be called."""


class DueTodayView(BaseModel):
    """A promise due today with nothing set aside, whose remedy one command could set aside for it now."""

    visit: str
    villager: PersonView
    remedy: CounterRemedyView
    how: Literal["set_aside", "make"]
    """The command that would be accepted: "set_aside" when the shelf holds one, else "make" with `aside` naming `visit`."""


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
    stays: list[StayView]
    """The commissions of the lapses that lapse on the way but whose object stays with the shop, each with its last night;
    not in `lapses`, and the commission itself is gone from the ledger and its promise broken."""
    stays_gone: list[StayView]
    """The objects that stayed and go as a new day begins on the way: their last night is past. Lost, though no
    commission goes with them."""
    gives_way: list[RingView]
    """The rings on the wall that give way unrenewed as a new day begins on the way, as the wall shows them now; empty
    when play lands today."""
    skipped: list[DayView]
    """The days passed without play, the day after today through the day before `arrives`; empty when play lands today
    or tomorrow. The game passes days only with nothing left open."""
    skip_line: LineView | None
    """The line in the shop's voice for the days skipped, as the command's result says it: the arc's own when they follow an
    arc's end, else the one composed from what passed (`views/days/passed.py`) without its count of days passed, which the
    button says; None when no day is skipped or the composed line has nothing but the count."""
    passing: list[LineView]
    """The short lines for what rides along on played days and goes unseen as `skipped` passes (Ebba at the back step)."""
    wants: list[LineView]
    """For each want that holds the slot, the line in the shop's voice saying ending the slot lets it go ("The eels go
    unsalted today."), in the order the wants were seen. Once walked past, a want holds no slot and is listed here no
    more."""
    cart: LineView | None
    """On a cart afternoon with a lot still unbought, the line saying the cart goes on without the shop's order; None otherwise."""
    cart_last: list[LineView]
    """Under `cart`, for each open promise whose last cart in its window this is and whose lot is unbought, in ledger order,
    the line saying no other cart brings what it lacks before it is due; empty otherwise."""
    due_today: list[DueTodayView]
    """The promises that fall due today and could still be kept in this slot, in ledger order, each judged alone; empty when
    nothing can be done for any now. The page asks before the slot passes; ending it is never refused."""
    due_today_all: bool
    """Every one of `due_today` could be kept in this slot, one after another; False when they need the same stock or hours."""
    lets_go: bool
    """Ending the slot lets something go: a beat `ahead`, a want, a lapse, a stay going, a ring giving way, the cart's lots (`cart`) or the time to keep a promise (`due_today`). The page asks first only then;
    with nothing to lose it ends the slot as asked."""


class EndLandsView(BaseModel):
    """Where `end_slot` would land, for the End control's label; the engine's own preview, so it is what the command does."""

    slot: Literal["morning", "afternoon", "night"]
    day: DayView
    past_next: bool
    """Play lands beyond the next slot: a later slot than the one after this, or a later day than the next; the control
    then names the landing."""


def end_lands_view(state: engine.State, world: engine.World) -> EndLandsView:
    preview = engine.preview_end_slot(state, world)
    return EndLandsView(slot=preview.next_slot.value, day=day_shown(state, world, preview.arrives), past_next=preview.past_next)


def _who(world: engine.World, beat: str) -> list[PersonView]:
    visit = next((v for v in world.content.visits if v.id == beat), None)
    cast = [visit.villager] if visit is not None else next(s.cast for s in world.content.scenes if s.id == beat)
    return [person(world.content, c) for c in cast]


def _ahead(one: engine.Ahead, state: engine.State, world: engine.World) -> AheadView:
    due = None if one.due is None else day_at(state, world, one.due)
    owes = {o.visit: o.owes or "" for o in state.ledger}
    names = {r.id: r.name for r in world.content.remedies}
    return AheadView(beat=one.beat, kind=one.kind, effect=one.effect, who=_who(world, one.beat), due=due,
                     takes=[CounterRemedyView(id=r, name=names[r]) for r in (*(owes[v] for v in one.takes), *([one.collects] if one.collects else []))])


def _lapse(due: engine.Due, state: engine.State, world: engine.World) -> LedgerView:
    """A commission that resolves to nothing, as the ledger shows an open one; it may be one the slot's beats open."""
    return ledger_entry(state, world, due.ref, due.day, lapsing=True)


def _stay(due: engine.Stay, state: engine.State, world: engine.World) -> StayView:
    visit = next(v for v in world.content.visits if v.id == due.ref)
    ring = engine.stay_ring(world, due.ref, due.day)
    name = next((r.name for r in world.content.rings if r.id == ring), "")
    return StayView(visit=due.ref, villager=person(world.content, visit.villager), ring=name, until=day_at(state, world, due.day))


def _giving(due: engine.Due, state: engine.State, world: engine.World) -> RingView:
    return ring_view(state, world, next(h for h in state.wall if h.ring == due.ref))


def _wants(state: engine.State, world: engine.World, scenes: tuple[str, ...]) -> list[LineView]:
    wants = {s.id: s.wants for s in world.content.scenes}
    return [line_view(world.content, w.let_go, state) for s in scenes if (w := wants[s]) is not None]


def _skip_line(preview: engine.EndSlotPreview, state: engine.State, world: engine.World) -> LineView | None:
    if not preview.skipped:
        return None
    if preview.skip_line is not None:
        return line_view(world.content, preview.skip_line, state)
    return days_passed_line(engine.apply(state, engine.EndSlot(), world), world, list(preview.skipped),
                            preview.arrives.day - state.day, opener=False)


def _due_today(one: DueToday, world: engine.World) -> DueTodayView:
    villager = world.content.visit_by_id[one.visit].villager
    name = next(r.name for r in world.content.remedies if r.id == one.remedy)
    return DueTodayView(visit=one.visit, villager=person(world.content, villager), remedy=CounterRemedyView(id=one.remedy, name=name), how=one.how)


def end_slot_view(state: engine.State, world: engine.World) -> EndSlotPreviewView:
    preview = engine.preview_end_slot(state, world)
    cart = unbought_line(state, world)
    due, due_all = due_today(state, world)
    staying = {s.ref for s in preview.stays if not s.gone}
    return EndSlotPreviewView(ahead=[_ahead(a, state, world) for a in preview.ahead], hours_unspent=preview.hours_unspent,
                              next_slot=preview.next_slot.value, arrives=day_shown(state, world, preview.arrives),
                              lapses=[_lapse(d, state, world) for d in preview.lapses if d.kind == "commission" and d.ref not in staying],
                              stays=[_stay(s, state, world) for s in preview.stays if not s.gone],
                              stays_gone=[_stay(s, state, world) for s in preview.stays if s.gone],
                              gives_way=[_giving(d, state, world) for d in preview.lapses if d.kind == "ring"],
                              skipped=[day_shown(state, world, d) for d in preview.skipped],
                              skip_line=_skip_line(preview, state, world),
                              passing=passing_lines(world.content, preview.passing, state),
                              wants=_wants(state, world, preview.wants), cart=cart,
                              cart_last=[] if cart is None else unbought_last(state, world),
                              due_today=[_due_today(d, world) for d in due], due_today_all=due_all,
                              lets_go=bool(preview.ahead or preview.wants or preview.lapses or preview.stays or due or cart is not None))
