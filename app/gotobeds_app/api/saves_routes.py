"""The saves routes; playing one is play_routes.py. A save's own build rule (Unavailable "newer_build") answers 503 here like any unavailable save."""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from ..saves.interface import MAX_SAVES, NotFound
from .errors import RATE_LIMITED, ErrorBody
from .routing.replay import ReplayRoute
from .save_views import SaveInfo, account_infos, summarised
from .session import Account, SaveId, Svc, client_address, set_cookie

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["saves"])


class SaveList(BaseModel):
    saves: list[SaveInfo]
    max_saves: int


@router.get("/saves", response_model=SaveList, responses={503: {"model": ErrorBody}})
def list_saves(account: Account, svc: Svc) -> SaveList:
    """The account's saves, oldest first, each with its number and its in-game date from replaying its log."""
    return SaveList(saves=[] if account is None else account_infos(svc, account), max_saves=MAX_SAVES)


@router.post("/saves", status_code=201, response_model=SaveInfo,
             responses={409: {"model": ErrorBody}, 503: {"model": ErrorBody}} | RATE_LIMITED)
def create_save(account: Account, svc: Svc, request: Request, response: Response) -> SaveInfo:
    """Makes the browser's account, and its session cookie, when it has none: 429 `rate_limited` when its client has
    made ACCOUNTS_PER_CLIENT in the window (accounts/interface.py). A browser with a session is never limited here."""
    if account is None:
        new = svc.accounts.create(client_address(request))
        account = new.account_id
        set_cookie(request, response, new.token)
    return summarised(svc, account, svc.saves.create(account))


@router.get("/saves/{save_id}", response_model=SaveInfo, responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def get_save(save_id: SaveId, account: Account, svc: Svc) -> SaveInfo:
    """Through `load`, so a save a newer build last wrote answers 503 here as it will for its commands."""
    if account is None:
        raise NotFound()
    return summarised(svc, account, svc.saves.load(account, save_id).info)


@router.delete("/saves/{save_id}", status_code=204, responses={404: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def delete_save(save_id: SaveId, account: Account, svc: Svc) -> None:
    """Removes the save for good, the account's last one included: the account stays (docs/decisions/account.md, "The
    account is the browser")."""
    if account is None:
        raise NotFound()
    svc.saves.delete(account, save_id)
