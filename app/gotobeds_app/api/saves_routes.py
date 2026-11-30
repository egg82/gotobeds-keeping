"""The saves routes; playing one is play_routes.py. A save's own build rule (Unavailable "newer_build") answers 503 here like any unavailable save."""

from datetime import datetime

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from ..saves.interface import MAX_SAVES, Info, NotFound
from .errors import RATE_LIMITED, ErrorBody
from .replay import ReplayRoute
from .session import Account, Svc, client_address, set_cookie

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["saves"])


class SaveInfo(BaseModel):
    save_id: int
    created_at: datetime
    updated_at: datetime
    commands: int


class SaveList(BaseModel):
    saves: list[SaveInfo]
    max_saves: int


def _info(info: Info) -> SaveInfo:
    return SaveInfo(save_id=info.save_id, created_at=info.created_at, updated_at=info.updated_at, commands=info.commands)


@router.get("/saves", response_model=SaveList, responses={503: {"model": ErrorBody}})
def list_saves(account: Account, svc: Svc) -> SaveList:
    found = [] if account is None else svc.saves.list(account)
    return SaveList(saves=[_info(i) for i in found], max_saves=MAX_SAVES)


@router.post("/saves", status_code=201, response_model=SaveInfo,
             responses={409: {"model": ErrorBody}, 503: {"model": ErrorBody}} | RATE_LIMITED)
def create_save(account: Account, svc: Svc, request: Request, response: Response) -> SaveInfo:
    """Makes the browser's account, and its session cookie, when it has none: 429 `rate_limited` when its client has
    made ACCOUNTS_PER_CLIENT in the window (accounts/interface.py). A browser with a session is never limited here."""
    if account is None:
        new = svc.accounts.create(client_address(request))
        account = new.account_id
        set_cookie(response, new.token)
    return _info(svc.saves.create(account))


@router.get("/saves/{save_id}", response_model=SaveInfo, responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_save(save_id: int, account: Account, svc: Svc) -> SaveInfo:
    """Through `load`, so a save a newer build last wrote answers 503 here as it will for its commands."""
    if account is None:
        raise NotFound()
    return _info(svc.saves.load(account, save_id).info)


@router.delete("/saves/{save_id}", status_code=204, responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def delete_save(save_id: int, account: Account, svc: Svc) -> None:
    if account is None:
        raise NotFound()
    svc.saves.delete(account, save_id)
