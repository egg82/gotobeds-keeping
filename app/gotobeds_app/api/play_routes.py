"""Playing a save: its state, one command at a time, and read-only previews of ending a slot and of waits. The engine decides; the page
sends what the player did and draws what comes back (docs/engineering.md, "Shape: API first, one image, pods split by
what scales").

A command names `after`, the log length the page last saw; a log that has moved on (another tab, a retried request
that already landed) answers 409 `stale` and writes nothing, and the page reloads the state. A command the rules
refuse answers 422 with the engine's reason code. A client past its limit on commands (accounts/interface.py) answers
429 `too_many_commands`, and nothing is written. The world is the app's (`Services.world`)."""

from fastapi import APIRouter, Request
from pydantic import BaseModel, JsonValue

from .. import engine
from ..saves.interface import Command, NotFound, Stale
from .errors import COMMANDS_LIMITED, ErrorBody
from .case_routes import CharmView, PieceView, StepView, SubjectView, UnthreadingView
from .views.said import said_lines
from .play_views import CommandResult, StateView, WaitPreviewView, preview_view, state_view
from .place_routes import kept_place
from .place_views import next_place, place_view
from .routing.replay import ReplayRoute
from .schedule_views import ScheduleView, schedule_view
from .save_views import current, loaded
from .time_views import EndSlotPreviewView, WaitablesView, end_slot_view, passing, waitables_view
from .session import Account, SaveId, Svc, client_address
from .views.achievements import keep_earned
from .views.grimoire import GrimoireView, grimoire_view

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["play"])


class CommandBody(BaseModel):
    after: int
    kind: str
    payload: dict[str, JsonValue]


@router.get("/saves/{save_id}/state", response_model=StateView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_state(save_id: SaveId, account: Account, svc: Svc) -> StateView:
    if account is None:
        raise NotFound()
    stored, state = current(svc, account, save_id)
    return state_view(save_id, state, svc.world, later_save=stored.info.number > 1)


@router.get("/saves/{save_id}/wait-preview", response_model=WaitPreviewView,
            responses={404: {"model": ErrorBody}, 422: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_wait_preview(save_id: SaveId, target: str, account: Account, svc: Svc) -> WaitPreviewView:
    """What a `wait_for` command naming `target` (a feast or event id) would pass, from the save's current state."""
    if account is None:
        raise NotFound()
    state = current(svc, account, save_id)[1]
    return preview_view(engine.preview_wait(state, svc.world, target), state, svc.world)


@router.get("/saves/{save_id}/end-slot-preview", response_model=EndSlotPreviewView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_end_slot_preview(save_id: SaveId, account: Account, svc: Svc) -> EndSlotPreviewView:
    """What an `end_slot` command would let go and where it lands, from the save's current state. Never refused."""
    if account is None:
        raise NotFound()
    return end_slot_view(current(svc, account, save_id)[1], svc.world)


@router.get("/saves/{save_id}/waitable", response_model=WaitablesView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_waitable(save_id: SaveId, account: Account, svc: Svc) -> WaitablesView:
    """Every feast and event a `wait_for` could name from the save's current state, each with its preview or why not."""
    if account is None:
        raise NotFound()
    return waitables_view(current(svc, account, save_id)[1], svc.world)


@router.get("/saves/{save_id}/schedule", response_model=ScheduleView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_schedule(save_id: SaveId, account: Account, svc: Svc) -> ScheduleView:
    """The wall calendar's week from the save's current state: certain supply for today and the next two days, rumours
    beyond, and who is expected each day."""
    if account is None:
        raise NotFound()
    return schedule_view(current(svc, account, save_id)[1], svc.world)


@router.get("/saves/{save_id}/grimoire", response_model=GrimoireView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_grimoire(save_id: SaveId, account: Account, svc: Svc) -> GrimoireView:
    """The grimoire from the save's current state: its ingredient and customer pages and what is written on them.
    Reading it is free and changes nothing."""
    if account is None:
        raise NotFound()
    return grimoire_view(current(svc, account, save_id)[1], svc.world, svc.named)


@router.get("/saves/{save_id}/unthreadings/{case_id}", response_model=UnthreadingView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_unthreading(save_id: SaveId, case_id: str, account: Account, svc: Svc) -> UnthreadingView:
    """A releasing case opened on its keeping as the save's wall holds it: the whole cord with the charms earlier
    releasings took off or freed marked gone, the other visits' charms marked inert, the subjects they freed settled,
    and the hours a releasing from there needs."""
    if account is None or case_id not in svc.unthreads:
        raise NotFound()
    table = svc.unthread_table(case_id, current(svc, account, save_id)[1].wall)
    if table is None:
        raise NotFound()
    return UnthreadingView(
        id=table.id, frees=list(table.frees), settled=list(table.settled), hours=table.hours, done=table.done,
        gone=list(table.gone), inert=list(table.inert),
        charms=[CharmView(id=c.id, name=c.name, kind=c.kind, names=c.names, asks=c.asks, rule=c.rule) for c in table.charms],
        subjects=[SubjectView(id=i, name=n) for i, n in table.subjects],
        guide=[StepView(act=s.act, charm=s.charm, at=s.at, lights=[PieceView(kind=k, id=i) for k, i in s.lights], do=s.do,
                        why=s.why) for s in table.steps])


@router.post("/saves/{save_id}/commands", response_model=CommandResult,
             responses={404: {"model": ErrorBody}, 409: {"model": ErrorBody},
                        422: {"model": ErrorBody, "description": "Refused, nothing written: `error` is the rules' reason, "
                              "`log_full` when the save's log is at its cap (MAX_COMMANDS, saves/interface.py), or "
                              "`bad_request` for a body that fails validation."},
                        503: {"model": ErrorBody}, **COMMANDS_LIMITED})
def post_command(save_id: SaveId, body: CommandBody, request: Request, account: Account, svc: Svc) -> CommandResult:
    if account is None:
        raise NotFound()
    command = engine.from_wire(body.kind, dict(body.payload))
    stored = svc.saves.load(account, save_id)
    if body.after != stored.info.commands:
        raise Stale(stored.info.commands)
    before = loaded(svc, account, save_id, stored)[1]
    state = engine.apply(before, command, svc.world)
    passed, skip_said = passing(before, command, svc.world)
    kind, payload = engine.to_wire(command)
    svc.saves.append(account, save_id, body.after, [Command(kind, payload, engine.beat_kind(command, before, state))], snapshot=engine.state_to_wire(state),
                     count=svc.accounts.command_count(client_address(request)))
    keep_earned(svc, account, state)
    said, meets = said_lines(before, state, command, svc.world)
    view = state_view(save_id, state, svc.world, later_save=stored.info.number > 1)
    place = next_place(kept_place(svc, account, save_id), before, state, command, said + skip_said, passed, svc.world)
    svc.places.put(account, save_id, place)
    return CommandResult(state=view, passed=passed, said=said + skip_said, meets=meets,
                         place=place_view(place, state, svc.world))
