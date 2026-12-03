"""Who is asking: the session cookie and the dependencies the routes read it through. The cookie is the browser's session
(accounts/interface.py); it is set when a session is made and again on each request that finds one, so a browser in use
never reaches the end of its max-age."""

from typing import Annotated

from fastapi import Depends, Request, Response

from ..saves.interface import NotFound
from ..services import Services

COOKIE = "__Host-gotobeds_session"   # the prefix makes browsers refuse it from any other subdomain
OLD_COOKIE = "gotobeds_session"      # the name before the prefix: read only while COOKIE is absent, then expired
MAX_AGE_S = 400 * 24 * 3600   # Chrome's longest cookie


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
    """Sets the session under COOKIE, and expires the host-only OLD_COOKIE the request was read from."""
    response.set_cookie(COOKIE, token, max_age=MAX_AGE_S, path="/", secure=True, httponly=True, samesite="lax")
    if COOKIE not in request.cookies and OLD_COOKIE in request.cookies:
        response.delete_cookie(OLD_COOKIE, path="/", secure=True, httponly=True, samesite="lax")


def current(request: Request, response: Response, svc: Svc) -> int | None:
    """The account of the request's session, or None for no cookie or one that names no live session."""
    token = session_token(request)
    if token is None:
        return None
    account_id = svc.accounts.who(token)
    if account_id is not None:
        set_cookie(request, response, token)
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
