"""The minigames' cases, read-only: a diagnosis table as the grimoire shows it, never what is true of the customer, and a
ring threading, releasing or calling case as the page plays it, never which rings hold, which plans release or which
bottles call."""

from fastapi import APIRouter
from pydantic import BaseModel

from .. import engine
from ..saves.interface import NotFound
from ..services import Services
from .back_room_views import RingView, ring_view
from .errors import ErrorBody
from .routing.replay import ReplayRoute
from .views.bottle import BottleView, bottle_view
from .views.case_record import FamilyRecordView, family_record
from .save_views import current
from .session import Account, SaveId, Svc

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["play"])


class FeatureView(BaseModel):
    id: str
    name: str
    ring: RingView | None
    """The keeping that is this feature's evidence, as the back-room wall draws it (hung now, or as the visit would hang
    it), without its renewal: read-only. None when the feature has no ring."""
    record: FamilyRecordView | None
    """The case family's last record in the grimoire, which is this feature's evidence; None when the feature names no
    family. A feature with a record is evidence only: it is never marked, no condition's `has` names it, and it is never
    the only evidence the case needs."""


class ConditionView(BaseModel):
    id: str
    name: str
    ends: str
    """The grimoire's line for the condition."""
    has: dict[str, str]
    """Feature id to what the grimoire says this condition shows for it: "yes", "no" or "either" ("either" agrees with
    any mark). Names every markable feature of the case (every one without a `record`)."""


class RemedyView(BaseModel):
    id: str
    name: str
    treats: list[str]
    """Condition ids the grimoire lists this remedy for. A remedy outside the pairing fizzles when served."""


class CaseView(BaseModel):
    """One customer's table as the grimoire gives it. It carries nothing of the customer's truth (their real marks, so
    which condition is real) and no remedy's story `outcome` id: the player works the answer out from the reading."""

    id: str
    features: list[FeatureView]
    conditions: list[ConditionView]
    remedies: list[RemedyView]
    dilemma: bool
    """The case leaves two conditions standing, both true, so no mark chooses between them; the page says so once the
    marks leave two standing. Which two is never said."""


@router.get("/saves/{save_id}/cases/{case_id}", response_model=CaseView, responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_case(save_id: SaveId, case_id: str, account: Account, svc: Svc) -> CaseView:
    """The case's table, with each feature's evidence ring as the save's state shows it."""
    table = svc.tables.get(case_id)
    if account is None or table is None:
        raise NotFound()
    state = current(svc, account, save_id)[1]
    rings = {f.ring: ring_view(state, svc.world, engine.hanging(state, svc.world, f.ring), renewable=False)
             for f in table.features if f.ring is not None}
    return CaseView(id=table.id, features=[FeatureView(id=f.id, name=f.name, ring=None if f.ring is None else rings[f.ring],
                                                       record=None if f.family is None else
                                                       family_record(state, svc.world, svc.named, f.family))
                                           for f in table.features],
                    conditions=[ConditionView(id=c.id, name=c.name, ends=c.ends, has=dict(c.has)) for c in table.conditions],
                    remedies=[RemedyView(id=r.id, name=r.name, treats=list(r.treats)) for r in table.remedies],
                    dilemma=table.dilemma)


class CharmView(BaseModel):
    id: str
    name: str
    kind: str
    """"name", "hold", "free", "root" or "lead": what the charm does to the charms beside it."""
    names: str | None
    """For a `name` charm, the subject id it names to its neighbours; None otherwise."""
    asks: bool
    """A `name` charm that asks its subject first, so a hold made through it is one the subject can undo."""
    rule: str
    """The charm's one shown line."""


class SubjectView(BaseModel):
    id: str
    name: str


class PieceView(BaseModel):
    kind: str
    """"charm" or "subject"."""
    id: str


class StepView(BaseModel):
    """One guided step: only `act` is allowed while it is current."""

    act: str
    """"place" (thread `charm` at place `at`), "take" (take `charm` off the cord) or "commit" (tie the cord off, or
    unthread it)."""
    charm: str | None
    at: int | None
    lights: list[PieceView]
    do: str
    why: str
    """The rule that makes the step necessary."""


class ThreadingView(BaseModel):
    """A keeping to thread: `places` round the cord, each filled from `charms`, one to a place, so the ring holds
    `goal`. The `thread` command sends the charm ids in place order. It carries no answer: which verdicts hold are
    here (so the page can grey a tie-off that would be refused), but what each would lead to stays on the server."""

    id: str
    places: int
    charms: list[CharmView]
    subjects: list[SubjectView]
    goal: str
    """The subject id the keeping is for."""
    holds: list[str]
    """The goal's verdicts (`freed`, `unheld`, `asked`, `fast`) a tie-off holds on; on any other it is refused at no cost."""
    guide: list[StepView]
    """The guided First, in order; empty when the case is not guided."""
    done: str
    """The line the guided First ends on; empty when not guided."""
    everyday: bool
    """A daylight knot, tied at the counter for the visitor there by the `daylight` command (charm ids in place order as
    its `plan`), over the counter by day, for the serve hour."""
    thread: str | None
    """The `#rrggbb` colour a knot's thread is drawn in where the asker has their own (Wilf's stocking wool); null for the
    page's own thread."""
    side: str | None
    """The subject id a ring may hold too, winning with the side effect at a year more (the night work's `side` price);
    null when the case has none."""
    goal_line: str | None
    """The case's authored goal line, drawn over the ring in place of one built from `goal`; null for most cases."""


@router.get("/threadings/{case_id}", response_model=ThreadingView, responses={404: {"model": ErrorBody}})
def get_threading(case_id: str, account: Account, svc: Svc) -> ThreadingView:
    table = svc.rings.get(case_id)
    if account is None or table is None:
        raise NotFound()
    return ThreadingView(
        id=table.id, places=table.places, goal=table.goal, done=table.done, holds=list(table.holds), everyday=table.everyday,
        thread=table.thread, side=table.side, goal_line=table.goal_line,
        charms=[CharmView(id=c.id, name=c.name, kind=c.kind, names=c.names, asks=c.asks, rule=c.rule) for c in table.charms],
        subjects=[SubjectView(id=i, name=n) for i, n in table.subjects],
        guide=[StepView(act=s.act, charm=s.charm, at=s.at, lights=[PieceView(kind=k, id=i) for k, i in s.lights], do=s.do,
                        why=s.why) for s in table.steps])


@router.get("/callings/{case_id}", response_model=BottleView, responses={404: {"model": ErrorBody}})
def get_calling(case_id: str, account: Account, svc: Svc) -> BottleView:
    table = svc.bottles.get(case_id)
    if account is None or table is None:
        raise NotFound()
    return bottle_view(table)


class UnthreadingView(BaseModel):
    """A keeping to release from, as it hangs in the save now: `charms` the whole cord in order, clockwise from the top.
    Take charms in play off one at a time (the cord closes up behind each) until every subject in `frees` is freed and
    every other is still held, at most `hours` of them. The `unthread` command sends the charm ids in the order taken.
    It carries no answer: which plans release stays on the server."""

    id: str
    charms: list[CharmView]
    gone: list[str]
    """Charm ids off the cord already: an earlier releasing took them off or freed their subject. Drawn as gone."""
    inert: list[str]
    """Charm ids another visit's: they stay on the cord and keep their neighbours apart, but can't come off and do
    nothing, and a subject only they name stays held. Drawn dimmed."""
    subjects: list[SubjectView]
    frees: list[str]
    """The subject ids to free; every other subject must stay held."""
    settled: list[str]
    """Those of `frees` an earlier releasing on this keeping already freed: freed for good from the start, so met."""
    hours: int
    """The most charms that can come off: each costs an hour of the night's sleep."""
    guide: list[StepView]
    """The guided First, in order (`act` "take" or "commit"); empty when the case is not guided."""
    done: str
    """The line the guided First ends on; empty when not guided."""
    takes_off: list[str]
    """The charms a releasing that plays in one tap takes off, exactly those `unthread` with no charms removes, so the
    page can show them coming off; empty for any other case, whose answer stays on the server."""


def unthreading_view(svc: Services, case_id: str, state: engine.State) -> UnthreadingView | None:
    """A releasing case opened on its keeping as `state`'s wall holds it: the save now, or before a releasing whose
    walk-through a place keeps open. None for a case that is not shipped or a keeping not on the wall."""
    if case_id not in svc.unthreads:
        return None
    table = svc.unthread_table(case_id, state.wall)
    if table is None:
        return None
    hung = next((h for h in state.wall if h.ring == svc.unthreads[case_id].ring), None)
    takes_off = svc.world.releases[case_id].takes_off(*((hung.off, hung.settled) if hung else ((), ())))
    return UnthreadingView(takes_off=list(takes_off),
        id=table.id, frees=list(table.frees), settled=list(table.settled), hours=table.hours, done=table.done,
        gone=list(table.gone), inert=list(table.inert),
        charms=[CharmView(id=c.id, name=c.name, kind=c.kind, names=c.names, asks=c.asks, rule=c.rule) for c in table.charms],
        subjects=[SubjectView(id=i, name=n) for i, n in table.subjects],
        guide=[StepView(act=s.act, charm=s.charm, at=s.at, lights=[PieceView(kind=k, id=i) for k, i in s.lights], do=s.do,
                        why=s.why) for s in table.steps])
