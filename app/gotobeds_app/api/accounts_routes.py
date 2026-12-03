"""The accounts routes: who am I, a transfer code for another device, and joining one (accounts/interface.py)."""

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel

from ..saves.interface import MAX_SAVES
from .errors import RATE_LIMITED, ApiError, ErrorBody
from .routing.replay import ReplayRoute
from .save_views import SaveInfo, account_infos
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


class JoinPreview(BaseModel):
    """What joining with a code would do, from the same checks `join` makes."""

    here: list[SaveInfo]
    """This browser's live saves, which would move; empty when it has no session or already belongs to the code's account."""
    there: list[SaveInfo]
    """The code account's live saves, which stay."""
    max_saves: int
    """The cap on live saves per account: `here` and `there` together never pass it in an answer."""
    same_account: bool
    """The browser already belongs to the code's account: joining uses the code and moves nothing."""


@router.get("/me", response_model=Me, responses={503: {"model": ErrorBody}})
def me(account: Account) -> Me:
    return Me(account=account is not None)


@router.post("/transfer-code", response_model=TransferCode,
             responses={401: {"model": ErrorBody}, 503: {"model": ErrorBody}} | RATE_LIMITED)
def transfer_code(account: Account, svc: Svc) -> TransferCode:
    """A new code for this account; the account's earlier code stops working. 429 `rate_limited` past CODES_PER_ACCOUNT
    in the window (accounts/interface.py)."""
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


@router.post("/join-preview", response_model=JoinPreview,
             responses={400: {"model": ErrorBody}, 409: {"model": ErrorBody}, 503: {"model": ErrorBody}} | RATE_LIMITED)
def join_preview(body: JoinBody, request: Request, svc: Svc) -> JoinPreview:
    """What `join` with this code would move, changing nothing: the code stays usable. The answers `join` gives for a
    bad or expired code (400 `bad_code`) and for too many saves together (409 `join_refused`, nothing moves). It counts
    a code guess against the client like `join` does, so past the limit the answer is 429 `rate_limited`."""
    seen = svc.accounts.preview(request.cookies.get(COOKIE) or None, body.code, client_address(request))
    moving = [] if seen.here is None or seen.here == seen.there else account_infos(svc, seen.here)
    return JoinPreview(here=moving, there=account_infos(svc, seen.there), max_saves=MAX_SAVES,
                       same_account=seen.here == seen.there)
