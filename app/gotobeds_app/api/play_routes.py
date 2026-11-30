"""Playing a save: its state, and one command at a time. The engine decides; the page sends what the player did and
draws what comes back (docs/engineering.md, "Shape: API first, one image, pods split by what scales").

A command names `after`, the log length the page last saw; a log that has moved on (another tab, a retried request
that already landed) answers 409 `stale` and writes nothing, and the page reloads the state. A command the rules
refuse answers 422 with the engine's reason code."""

from fastapi import APIRouter
from pydantic import BaseModel, JsonValue

from .. import engine
from ..saves.interface import Command, NotFound, Stored
from .errors import ErrorBody
from .replay import ReplayRoute
from .session import Account, Svc

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["play"])


class StateView(BaseModel):
    save_id: int
    commands: int
    """The log's length: what the next command passes as `after`."""
    day: int
    month: int
    day_of_month: int
    weekday: str
    """Lower-case English name, "monday" to "sunday". The page never shows a year."""
    slot: str
    hours_left: int


class CommandBody(BaseModel):
    after: int
    kind: str
    payload: dict[str, JsonValue]


def replayed(stored: Stored) -> engine.State:
    """The state the stored log gives. A log the current rules refuse is a defect in a rules change, not the player's:
    it raises, and the request answers 500."""
    try:
        return engine.replay(stored.seed, [engine.from_wire(c.kind, dict(c.payload)) for c in stored.commands])
    except engine.Refused as refused:
        raise RuntimeError(f"stored log refused on replay: {refused.reason}") from refused


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def view(save_id: int, state: engine.State) -> StateView:
    on = engine.date_of(state.day)
    return StateView(save_id=save_id, commands=state.turn, day=state.day, month=on.month, day_of_month=on.day,
                     weekday=WEEKDAYS[on.weekday()], slot=state.slot.value, hours_left=state.hours_left)


@router.get("/saves/{save_id}/state", response_model=StateView,
            responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_state(save_id: int, account: Account, svc: Svc) -> StateView:
    if account is None:
        raise NotFound()
    return view(save_id, replayed(svc.saves.load(account, save_id)))


@router.post("/saves/{save_id}/commands", response_model=StateView,
             responses={404: {"model": ErrorBody}, 409: {"model": ErrorBody}, 422: {"model": ErrorBody},
                        503: {"model": ErrorBody}})
def post_command(save_id: int, body: CommandBody, account: Account, svc: Svc) -> StateView:
    if account is None:
        raise NotFound()
    command = engine.from_wire(body.kind, dict(body.payload))
    state = engine.apply(replayed(svc.saves.load(account, save_id)), command)
    kind, payload = engine.to_wire(command)
    svc.saves.append(account, save_id, body.after, [Command(kind, payload)])
    return view(save_id, state)
