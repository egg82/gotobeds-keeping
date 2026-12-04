"""Who is asking: the session cookie and the dependencies the routes read it through. The cookie is the browser's session
(accounts/interface.py); it is set when a session is made and again on each request that finds one, so a browser in use
never reaches the end of its max-age."""

import logging
from typing import Annotated

from fastapi import Depends, Request, Response

from .. import logs
from ..saves.interface import NotFound
from ..services import Services

COOKIE = "__Host-gotobeds_session"   # the prefix makes browsers refuse it from any other subdomain
OLD_COOKIE = "gotobeds_session"      # the name before the prefix: read when COOKIE names no session, then expired
MAX_AGE_S = 400 * 24 * 3600   # Chrome's longest cookie
log = logging.getLogger("gotobeds.api")


def services(request: Request) -> Services:
    found: Services = request.app.state.services
    return found


Svc = Annotated[Services, Depends(services)]


def session_token(request: Request) -> str | None:
    """The request's session token: COOKIE's, or OLD_COOKIE's from a browser that has not been back since the rename."""
    token = request.cookies.get(COOKIE)
    if token is None:
        token = request.cookies.get(OLD_COOKIE)
    return token or None


def set_cookie(request: Request, response: Response, token: str) -> None:
    """Sets the session under COOKIE, and expires the host-only OLD_COOKIE when the request held no COOKIE or the
    session came from OLD_COOKIE. A differing OLD_COOKIE beside a live COOKIE is left: it may be a sibling's."""
    response.set_cookie(COOKIE, token, max_age=MAX_AGE_S, path="/", secure=True, httponly=True, samesite="lax")
    old = request.cookies.get(OLD_COOKIE)
    if old is not None and (COOKIE not in request.cookies or old == token):
        response.delete_cookie(OLD_COOKIE, path="/", secure=True, httponly=True, samesite="lax")


def current(request: Request, response: Response, svc: Svc) -> int | None:
    """The account of the request's session, or None for no cookie or one that names no live session. COOKIE's session
    wins; OLD_COOKIE's is used whenever COOKIE names none, so a session from before the rename is never dropped for a
    fresh account. Each move to COOKIE is logged, so the first returning visit shows the rename worked."""
    new, old = request.cookies.get(COOKIE) or None, request.cookies.get(OLD_COOKIE) or None
    if new is not None:
        account_id = svc.accounts.who(new)
        if account_id is not None:
            if old is not None and old != new:
                logs.warning(log, "session.cookie_conflict", account=logs.tag(account_id),
                             old_account=logs.tag(svc.accounts.who(old)))
            set_cookie(request, response, new)
            return account_id
    if old is None:
        return None
    account_id = svc.accounts.who(old)
    if account_id is not None:
        logs.info(log, "session.cookie_moved", account=logs.tag(account_id), new="dead" if new else "absent")
        set_cookie(request, response, old)
    return account_id


def client_address(request: Request) -> str:
    """The client's address as uvicorn's proxy headers left it (`proxy_headers=True` in __main__.py, trusting
    X-Forwarded-For only from the IPs in FORWARDED_ALLOW_IPS), for the account limits only; never logged."""
    return request.client.host if request.client else ""


Account = Annotated[int | None, Depends(current)]

BIGINT = range(-2**63, 2**63)   # the column's range: an id outside it is no save's, so it is a missing save


def bounded_save_id(save_id: int) -> int:
    if save_id not in BIGINT:
        raise NotFound()
    return save_id


SaveId = Annotated[int, Depends(bounded_save_id)]
