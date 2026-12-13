"""Playing a save: its state, one command at a time, and read-only previews of ending a slot and of waits. The engine decides; the page
sends what the player did and draws what comes back (docs/engineering/shipping.md, "Shape: API first, one image, pods
split by what scales").

A command names `after`, the log length the page last saw; a log that has moved on (another tab, a retried request
that already landed) answers 409 `stale` and writes nothing, and the page reloads the state. A command the rules
refuse answers 422 with the engine's reason code. A client past its limit on commands (accounts/interface.py) answers
429 `too_many_commands`, and nothing is written. The world is the app's (`Services.world`)."""

import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, JsonValue

from .. import engine, logs
from ..engine.counter.lapsing.pool_echo import dropped, held
from ..saves.interface import Command, NotFound, Stale
from .errors import COMMANDS_LIMITED, ErrorBody, RefusedBody
from .line_views import line_view
from .case_routes import UnthreadingView, unthreading_view
from .views.said import said_lines
from .play_views import CommandResult, StateView, WaitPreviewView, preview_view, state_view
from .place.views import next_place, place_view
from .routing.replay import ReplayRoute
from .schedule_views import ScheduleView, schedule_view
from .save_views import current, loaded
from .time_views import EndSlotPreviewView, WaitablesView, end_slot_view, passing, waitables_view
from .session import Account, SaveId, Svc, client_address
from .views.achievements import keep_earned
from .views.grimoire import GrimoireView, grimoire_view

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["play"])
log = logging.getLogger("gotobeds.api")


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
    state = current(svc, account, save_id)[1]
    return end_slot_view(state, svc.world)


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
    view = unthreading_view(svc, case_id, current(svc, account, save_id)[1])
    if view is None:
        raise NotFound()
    return view


@router.get("/saves/{save_id}/rings/{ring_id}/cord", response_model=UnthreadingView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_ring_cord(save_id: SaveId, ring_id: str, account: Account, svc: Svc) -> UnthreadingView:
    """A ring on the wall drawn as it hangs, for a screen that shows what a working is paid for: the cord of any releasing
    case written for it, with the charms already off marked gone and no guided First. 404 for a ring that is not on the
    wall or has no cord written."""
    state = current(svc, account, save_id)[1] if account is not None else None
    case_id = next((i for i, u in svc.unthreads.items() if u.ring == ring_id), None)
    if state is None or case_id is None or not any(h.ring == ring_id for h in state.wall):
        raise NotFound()
    view = unthreading_view(svc, case_id, state)
    if view is None:
        raise NotFound()
    return view.model_copy(update={"guide": [], "done": "", "takes_off": []})


@router.post("/saves/{save_id}/commands", response_model=CommandResult,
             responses={404: {"model": ErrorBody}, 409: {"model": ErrorBody},
                        422: {"model": RefusedBody, "description": "Refused, nothing written: `error` is the rules' reason, "
                              "`log_full` when the save's log is at its cap (MAX_COMMANDS, saves/interface.py), or "
                              "`bad_request` for a body that fails validation. `line` is what the asker says when a daylight "
                              "form is refused as a miss (`uncalled`), else None. `allows` is what a name may hold besides letters when `error` is "
                              "`bad_name`, else None."},
                        503: {"model": ErrorBody}, **COMMANDS_LIMITED})
def post_command(save_id: SaveId, body: CommandBody, request: Request, account: Account, svc: Svc) -> CommandResult | JSONResponse:
    if account is None:
        raise NotFound()
    command = engine.from_wire(body.kind, dict(body.payload))
    stored = svc.saves.load(account, save_id)
    if body.after != stored.info.commands:
        raise Stale(stored.info.commands)
    before = loaded(svc, account, save_id, stored)[1]
    try:
        state = engine.apply(before, command, svc.world)
    except engine.Refused as refused:
        if refused.line is None and refused.allows is None:
            raise
        miss = None if refused.line is None else line_view(svc.world.content, refused.line, before)
        allows = None if refused.allows is None else list(refused.allows)
        return JSONResponse(RefusedBody(error=refused.reason, line=miss, allows=allows).model_dump(), status_code=422)
    passed, skip_said = passing(before, state, command, svc.world)
    said, meets = said_lines(before, state, command, svc.world)
    place = next_place(save_id, stored.place, before, state, command, said + skip_said, passed, svc.world)
    kind, payload = engine.to_wire(command)
    svc.saves.append(account, save_id, body.after, [Command(kind, payload, engine.beat_kind(command, before, state))], snapshot=engine.state_to_wire(state),
                     count=svc.accounts.command_count(client_address(request)), place=place)
    keep_earned(svc, account, state)
    for visit, result, days in dropped(before, state, svc.world):
        logs.info(log, "pool_echo.dropped", save=save_id, visit=visit, result=result, days=days)
    for visit, result, day in held(before, state, svc.world):
        logs.info(log, "pool_echo.held", save=save_id, visit=visit, result=result, day=day)
    view = state_view(save_id, state, svc.world, later_save=stored.info.number > 1)
    return CommandResult(state=view, passed=passed, said=said + skip_said, meets=meets,
                         place=place_view(save_id, place, state, svc.world))
