"""The accounts routes: who am I, a transfer code for another device, and joining one (accounts/interface.py)."""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from .errors import RATE_LIMITED, ApiError, ErrorBody
from .replay import ReplayRoute
from .session import COOKIE, Account, Svc, client_address, set_cookie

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
             responses={400: {"model": ErrorBody}, 409: {"model": ErrorBody}, 503: {"model": ErrorBody}} | RATE_LIMITED)
def join(body: JoinBody, request: Request, response: Response, svc: Svc) -> JoinResult:
    """This browser joins the code's account; a browser with no session gets one. Every call counts a try against its
    client (GUESSES_PER_CLIENT in accounts/interface.py), so past it the answer is 429 `rate_limited`, whatever the code."""
    joined = svc.accounts.join(request.cookies.get(COOKIE) or None, body.code, client_address(request))
    if joined.token is not None:
        set_cookie(response, joined.token)
    return JoinResult(moved=joined.moved)
