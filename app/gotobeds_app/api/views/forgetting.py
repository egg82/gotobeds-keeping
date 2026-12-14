"""Forgetting at the hearth as the API shows it: a case's bundle for the page to play (`GET /api/forgettings/{case_id}`)
and each commission owed a forgetting, with what burning it costs."""

from fastapi import APIRouter
from pydantic import BaseModel

from ... import engine
from ...saves.interface import NotFound
from ..day_views import DayView, day_at, mark_day
from ..errors import ErrorBody
from ..routing.replay import ReplayRoute
from ..session import Account, Svc
from .sources import NeedView, need_views

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["play"])


class HerbView(BaseModel):
    id: str
    short: str
    """Its label on the bundle."""
    memory: str | None
    """What it holds, as it reads inside a sentence; None for moss that holds nothing and for every herb of a smoke."""
    effect: str | None
    """For a smoke's herb, what its smoke does, as it reads after "smoke"; None otherwise."""
    icon: str | None
    """The icon it is drawn with; None for its kind's."""
    kind: str
    """"reed" (burns, and passes fire along every tie), "myrtle" (burns one way) or "moss" (never burns)."""
    catches_from: str | None
    """For myrtle, the only herb it catches fire from; None otherwise."""
    passes_to: str | None
    """For myrtle, the only herb it passes fire to; None when it passes to nothing, and for every other kind."""
    rule: str
    """The herb's one shown line."""
    x: float
    """Where its card sits across the bundle: a percentage of the bundle's width."""
    y: float
    """Where its card sits down the bundle: em from the top."""


class TieView(BaseModel):
    id: str
    herbs: list[str]
    """The two herb ids it binds."""


class PieceView(BaseModel):
    kind: str
    """"herb" or "tie"."""
    id: str


class BurnStepView(BaseModel):
    """One guided step: only `act` is allowed while it is current."""

    act: str
    """"light" or "wet" (`herb`), "cut" (`tie`) or "commit" (light the bundle)."""
    herb: str | None
    tie: str | None
    lights: list[PieceView]
    do: str
    why: str
    """The rule that makes the step necessary."""


class ForgettingView(BaseModel):
    """A bundle to burn: light one herb, wet at most one so it will not catch and cut at most one tie so fire cannot
    cross it, so that every herb in `burn` burns and none in `spare` does. The `burn` command sends the plan. It carries
    no answer: which plans forget, and what each would lead to, stay on the server."""

    id: str
    everyday: bool
    """A smoke: bound at the counter for the visitor there by the `daylight` command (plan: the herb to light, the herb to
    wet and the tie to cut, each "" for none), costing the hour and no memory; false for a forgetting burnt at night."""
    herbs: list[HerbView]
    height: float
    """The bundle's height in em, down to the lowest card's bottom."""
    ties: list[TieView]
    burn: list[str]
    """The herb ids whose memories the forgetting is for."""
    spare: list[str]
    """The herb ids that must not burn."""
    wish: str | None
    """A herb the asker would rather keep, which the forgetting may take or leave; None when there is none."""
    guide: list[BurnStepView]
    """The guided First, in order; empty when the case is not guided."""
    done: str
    """The line the guided First ends on; empty when not guided."""


@router.get("/forgettings/{case_id}", response_model=ForgettingView, responses={404: {"model": ErrorBody}})
def get_forgetting(case_id: str, account: Account, svc: Svc) -> ForgettingView:
    table = svc.forgettings.get(case_id)
    if account is None or table is None:
        raise NotFound()
    return ForgettingView(
        id=table.id, everyday=table.smoke, burn=list(table.burn), spare=list(table.spare), wish=table.wish, done=table.done,
        height=table.height,
        herbs=[HerbView(id=h.id, short=h.short, memory=h.memory, effect=h.effect, icon=h.icon, kind=h.kind, catches_from=h.catches_from,
                        passes_to=h.passes_to, rule=h.rule, x=h.x, y=h.y) for h in table.herbs],
        ties=[TieView(id=i, herbs=[a, b]) for i, a, b in table.ties],
        guide=[BurnStepView(act=s.act, herb=s.herb, tie=s.tie, lights=[PieceView(kind=k, id=i) for k, i in s.lights],
                            do=s.do, why=s.why) for s in table.steps])


class ForgetWorkView(BaseModel):
    """A commission owed a forgetting, burnt at the hearth at night by the `burn` command: the burn's commit preview."""

    visit: str
    """What `burn` names as `visit`."""
    forgetting: str
    """The forgetting case to play, for `GET /api/forgettings/{case_id}`."""
    due: DayView
    """The last day it may be done."""
    hours: int
    """Hours of the night it takes: stated before the player commits, and exactly what it costs."""
    fewest: int
    """The fewest memories of the shopkeeper's own it can be done for: one per herb burnt."""
    needs: list[NeedView]
    """The herb-bed plants the bundle binds, each spent by the burn whatever it lights, with what the shop lacks now."""
    blanks: list[str]
    """The remedies whose labels go blank, in the order memories are spent: a plan burning k herbs blanks the first k,
    exactly what `burn` spends. Fewer than the bundle's herbs when fewer recipes have been made."""
    workable: bool
    """`burn` would be accepted now with a plan that forgets for no more memories than `blanks` holds: it is night, the
    night has the hours, there are memories enough for the fewest, and the shop holds every plant in `needs`."""
    refused: str | None
    """Why `burn` would be refused before the bundle is lit, the engine's code; None when workable."""
    short_of_memories: bool
    """Even the fewest memories it can be done for are more than the recipes the shopkeeper has made: refused, said
    before the bundle is opened."""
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


def _remedy_name(world: engine.World, recipe: str) -> str:
    makes = next(r.makes for r in world.content.recipes if r.id == recipe)
    return next(r.name for r in world.content.remedies if r.id == makes)


def forget_work_view(state: engine.State, world: engine.World) -> list[ForgetWorkView]:
    return [ForgetWorkView(visit=w.visit, forgetting=w.forgetting, due=day_at(state, world, w.due), hours=w.hours,
                           fewest=w.fewest, needs=need_views(state, world, engine.counted(world.forgettings[w.forgetting].binds)), blanks=[_remedy_name(world, r) for r in w.blanks], workable=w.refused is None, refused=w.refused,
                           short_of_memories=w.refused == "too_few_memories", sticks_mark=engine.sticks_next(state, world, 1),
                           mark_on=mark_day(state, world), flips_mark=engine.flips_next(state, world, 1), first=engine.first_working(state, "forgetting"))
            for w in engine.forget_work(state, world)]
