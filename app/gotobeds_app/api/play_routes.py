"""Playing a save: its state, one command at a time, and a read-only preview of a wait. The engine decides; the page
sends what the player did and draws what comes back (docs/engineering.md, "Shape: API first, one image, pods split by
what scales").

A command names `after`, the log length the page last saw; a log that has moved on (another tab, a retried request
that already landed) answers 409 `stale` and writes nothing, and the page reloads the state. A command the rules
refuse answers 422 with the engine's reason code. The calendar is the app's (`Services.calendar`)."""

from fastapi import APIRouter
from pydantic import BaseModel, JsonValue

from .. import engine
from ..saves.interface import Command, NotFound, Stored
from .errors import ErrorBody
from .play_views import CommandResult, StateView, WaitPreviewView, day_view, preview_view, state_view
from .replay import ReplayRoute
from .session import Account, Svc

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["play"])


class CommandBody(BaseModel):
    after: int
    kind: str
    payload: dict[str, JsonValue]


def replayed(stored: Stored, calendar: engine.Calendar) -> engine.State:
    """The state the stored log gives. A log the current rules refuse is a defect in a rules change, not the player's:
    it raises, and the request answers 500."""
    try:
        return engine.replay(stored.seed, [engine.from_wire(c.kind, dict(c.payload)) for c in stored.commands], calendar)
    except engine.Refused as refused:
        raise RuntimeError(f"stored log refused on replay: {refused.reason}") from refused


@router.get("/saves/{save_id}/state", response_model=StateView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_state(save_id: int, account: Account, svc: Svc) -> StateView:
    if account is None:
        raise NotFound()
    return state_view(save_id, replayed(svc.saves.load(account, save_id), svc.calendar), svc.calendar)


@router.get("/saves/{save_id}/wait-preview", response_model=WaitPreviewView,
            responses={404: {"model": ErrorBody}, 422: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_wait_preview(save_id: int, target: str, account: Account, svc: Svc) -> WaitPreviewView:
    """What a `wait_for` command naming `target` (a feast or event id) would pass, from the save's current state."""
    if account is None:
        raise NotFound()
    state = replayed(svc.saves.load(account, save_id), svc.calendar)
    return preview_view(engine.preview_wait(state, svc.calendar, target))


@router.post("/saves/{save_id}/commands", response_model=CommandResult,
             responses={404: {"model": ErrorBody}, 409: {"model": ErrorBody}, 422: {"model": ErrorBody},
                        503: {"model": ErrorBody}})
def post_command(save_id: int, body: CommandBody, account: Account, svc: Svc) -> CommandResult:
    if account is None:
        raise NotFound()
    command = engine.from_wire(body.kind, dict(body.payload))
    before = replayed(svc.saves.load(account, save_id), svc.calendar)
    state = engine.apply(before, command, svc.calendar)
    passed = []
    if isinstance(command, engine.WaitFor):
        passed = [day_view(d) for d in engine.preview_wait(before, svc.calendar, command.target).days]
    kind, payload = engine.to_wire(command)
    svc.saves.append(account, save_id, body.after, [Command(kind, payload)])
    return CommandResult(state=state_view(save_id, state, svc.calendar), passed=passed)
