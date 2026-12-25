"""The witch bottle as the play routes show it: a calling case as the page plays it, never which bottles call, and a
commission owed a calling back with its seal preview."""

from pydantic import BaseModel

from ... import engine
from ...services import BottleTable
from ..day_views import DayView, day_at, mark_day
from .items import PersonView, person
from .wall.let_go import LetGoView, let_go_view


class BottleItemView(BaseModel):
    id: str
    name: str
    kind: str
    """"call", "narrow", "turn_back", "gentle", "reach" or "block": what the item does to the layer beneath it."""
    calls: list[str]
    """For a `call` or `narrow`, the subject ids it reaches; empty otherwise."""
    ingredient: str | None
    """The stock item a sealed bottle uses up for this layer (the sundew), or None: sealing without it held is refused."""
    rule: str
    """The item's one shown line."""


class BottleSubjectView(BaseModel):
    id: str
    name: str
    living: bool
    """A `turn_back` layer turns the living back."""
    fen: bool
    """Taken in the fen: a call reaches them only with a `reach` layer beneath it."""


class BottlePieceView(BaseModel):
    kind: str
    """"item" or "subject"."""
    id: str


class BottleStepView(BaseModel):
    """One guided step: only `act` is allowed while it is current."""

    act: str
    """"add" (put `item` in as the top layer) or "seal"."""
    item: str | None
    lights: list[BottlePieceView]
    do: str
    why: str
    """The rule that makes the step necessary."""


class BottleView(BaseModel):
    """A bottle to seal: put `items` in as layers, bottom first, each at most once and at most `layers` of them, so
    that exactly the subjects `comes` come, gentle as `gentle` says. The `call_back` command (the `bottle` command for an
    `everyday` one) sends the item ids bottom first. It carries no answer: which bottles call, and what each would lead to, stay on the server."""

    id: str
    items: list[BottleItemView]
    subjects: list[BottleSubjectView]
    comes: list[str]
    gentle: bool
    layers: int
    laid: list[str]
    """Item ids already in the bottle when it opens, bottom first: they are in the plan, count toward `layers`, and cannot
    be taken out. The guide's steps are for the layers put in on top of them."""
    guide: list[BottleStepView]
    """The guide, in order, ending in the seal; empty when the case has none."""
    done: str
    """The line the guided First ends on; empty when not guided."""
    everyday: bool
    """An everyday bottle, made up at the counter for the visitor there by the `bottle` command: a brown crock on the
    counter by day, costing the serve hour and nothing else. False for a calling back, sealed in the back room."""


def bottle_view(table: BottleTable) -> BottleView:
    return BottleView(
        id=table.id, comes=list(table.comes), gentle=table.gentle, layers=table.layers, laid=list(table.laid), done=table.done,
        everyday=table.everyday,
        items=[BottleItemView(id=i.id, name=i.name, kind=i.kind, calls=list(i.calls), ingredient=i.ingredient, rule=i.rule)
               for i in table.items],
        subjects=[BottleSubjectView(id=s.id, name=s.name, living=s.living, fen=s.fen) for s in table.subjects],
        guide=[BottleStepView(act=s.act, item=s.item, lights=[BottlePieceView(kind=k, id=i) for k, i in s.lights], do=s.do,
                              why=s.why) for s in table.steps])


class CallWorkView(BaseModel):
    """A commission owed a calling back, done in the back room at night by the `call_back` command: the seal's preview."""

    visit: str
    """What `call_back` names as `visit`."""
    calling: str
    """The calling case to play, for `GET /api/callings/{case_id}`."""
    villager: PersonView
    """The patron of the visit: who asked, also when the commission lapsed and left the ledger."""
    ring: str
    """The ring a calling back hangs on the wall, with no due date: the water holds it."""
    name: str
    """That ring's name: what the calling is called on its slip and on the wall."""
    left_with_you: str | None
    """For a lapsed working that stays, what the patron left with the shop, with its article ("the mare's browband"):
    what the slip's let-go sends back; None otherwise."""
    due: DayView | None
    """The last day it may be done; None when the commission lapsed and the working stays on the listing."""
    stays_until: DayView | None
    """Set with a null `due`: the last day, with its date fields, whose night the lapsed working can still be called."""
    let_go: LetGoView | None
    """For a lapsed working that stays (`stays_until` set), what a `let_it_go` naming `visit` would do; None otherwise."""
    hours: int
    """Hours of the night it takes: stated before the player commits, and exactly what it costs."""
    years: int
    """Years sealing it costs the shopkeeper, paid only by a bottle that calls; exactly what it costs."""
    workable: bool
    """It is night and the night has the hours for a `call_back`. Stock is not checked, so this is true even when no
    bottle that calls can be sealed from what the shop holds."""
    refused: str | None
    """Why `call_back` would be refused before the bottle is read, the engine's code; None when workable."""
    sticks_mark: bool | None
    """Done tonight, the next reading of the water mark is stuck, counting this week's workings and releasings so far;
    None when no reading comes."""
    mark_on: DayView | None
    """The day of that reading, the one `sticks_mark` is about; None with it."""
    flips_mark: bool
    """As `RenewalView.flips_mark` (back_room_views.py)."""
    first: bool
    """The first case of this working the save has met: its guided First plays on this case, whichever it is
    (`engine.first_working`)."""


def call_work_view(state: engine.State, world: engine.World) -> list[CallWorkView]:
    names = {r.id: r.name for r in world.content.rings}
    patrons = {v.id: v.villager for v in world.content.visits}
    def day(n: int | None) -> DayView | None:
        return None if n is None else day_at(state, world, n)
    return [CallWorkView(visit=w.visit, calling=w.calling, villager=person(world.content, patrons[w.visit]), ring=w.ring,
                         name=names[w.ring], due=day(w.due), stays_until=day(w.stays_until),
                         left_with_you=None if w.stays_until is None else engine.stay_left_with_you(world, w.visit, w.stays_until),
                         let_go=None if w.stays_until is None else let_go_view(state, world, w.visit, promised_only=False), hours=w.hours, years=w.years,
                         workable=w.refused is None, refused=w.refused,
                         sticks_mark=engine.sticks_next(state, world, 1), mark_on=mark_day(state, world),
                         flips_mark=engine.flips_next(state, world, 1),
                         first=engine.first_working(state, "calling_back"))
            for w in engine.call_work(state, world)]
