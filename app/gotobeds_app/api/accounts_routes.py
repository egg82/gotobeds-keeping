"""The accounts routes: who am I, a transfer code for another device, and joining one (accounts/interface.py)."""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from .errors import ApiError, ErrorBody
from .replay import ReplayRoute
from .session import COOKIE, Account, Svc, set_cookie

router = APIRouter(prefix="/api", route_class=ReplayRoute, tags=["accounts"])


class Me(BaseModel):
    account: bool
    """The cookie names a live session."""


class TransferCode(BaseModel):
    code: str
    expires_in_s: int


class JoinBody(BaseModel):
    code: str


class JoinResult(BaseModel):
    moved: int
    """Live saves that came over from this browser's old account."""


@router.get("/me", response_model=Me, responses={503: {"model": ErrorBody}})
def me(account: Account) -> Me:
    return Me(account=account is not None)


@router.post("/transfer-code", response_model=TransferCode,
             responses={401: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def transfer_code(account: Account, svc: Svc) -> TransferCode:
    if account is None:
        raise ApiError(401, "no_session")
    made = svc.accounts.code(account)
    return TransferCode(code=made.code, expires_in_s=made.expires_in_s)


@router.post("/join", response_model=JoinResult,
             responses={400: {"model": ErrorBody}, 409: {"model": ErrorBody}, 503: {"model": ErrorBody}})
def join(body: JoinBody, request: Request, response: Response, svc: Svc) -> JoinResult:
    """This browser joins the code's account; a browser with no session gets one."""
    joined = svc.accounts.join(request.cookies.get(COOKIE) or None, body.code)
    if joined.token is not None:
        set_cookie(response, joined.token)
    return JoinResult(moved=joined.moved)
