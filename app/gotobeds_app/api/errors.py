"""Every error the API answers is JSON `{"error": "<code>"}`. The services raise their own errors (saves.interface,
accounts.interface); this maps each to its status and code, so a route never repeats the mapping."""

from http import HTTPStatus
from collections.abc import Mapping
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from ..accounts.interface import AccountsUnavailable, BadCode, JoinRefused, RateLimited
from ..engine import Refused
from ..saves.interface import LogFull, NotFound, Stale, TooManySaves, Unavailable
from .line_views import LineView
from .save_views import LogRefused

RETRY_AFTER_S = 5


class ErrorBody(BaseModel):
    error: str


class RefusedBody(ErrorBody):
    line: LineView | None = None
    """What the asker says at the counter when a daylight form is refused as a miss (nothing performed, nothing
    recorded); None for every other refusal."""
    allows: list[str] | None = None
    """For `bad_name`: what a name may hold besides letters, each as a plural word, in the order to name them; None for
    every other refusal."""


RETRY_AFTER = {"Retry-After": {"description": "Whole seconds until the same call is no longer refused for this limit.",
                                "schema": {"type": "integer", "minimum": 1}}}
RATE_LIMITED: dict[int | str, dict[str, Any]] = {
    429: {"model": ErrorBody, "description": "A limit on this client is reached (accounts/interface.py).", "headers": RETRY_AFTER}}
COMMANDS_LIMITED: dict[int | str, dict[str, Any]] = {
    429: {"model": ErrorBody, "headers": RETRY_AFTER,
          "description": "`too_many_commands`: this client has sent COMMANDS_PER_CLIENT commands this UTC day "
                         "(accounts/interface.py); nothing was written."}}
LIMIT_CODES = {"command": "too_many_commands"}
"""The error code of each limit with its own; every other limit answers `rate_limited`."""


class ApiError(Exception):
    def __init__(self, status: int, code: str) -> None:
        super().__init__(code)
        self.status = status
        self.code = code


def body(status: int, code: str, headers: Mapping[str, str] | None = None) -> JSONResponse:
    return JSONResponse({"error": code}, status_code=status, headers=headers)


def _unavailable() -> JSONResponse:
    """`newer_build` included: the newer build will answer the retry."""
    return body(503, "save_unavailable", {"Retry-After": str(RETRY_AFTER_S)})


def install(app: FastAPI) -> None:
    @app.exception_handler(ApiError)
    def api_error(request: Request, ex: ApiError) -> JSONResponse:
        return body(ex.status, ex.code)

    @app.exception_handler(NotFound)
    def not_found(request: Request, ex: NotFound) -> JSONResponse:
        return body(404, "not_found")

    @app.exception_handler(TooManySaves)
    def too_many(request: Request, ex: TooManySaves) -> JSONResponse:
        return body(409, "too_many_saves")

    @app.exception_handler(BadCode)
    def bad_code(request: Request, ex: BadCode) -> JSONResponse:
        return body(400, "bad_code")

    @app.exception_handler(JoinRefused)
    def join_refused(request: Request, ex: JoinRefused) -> JSONResponse:
        return body(409, "join_refused")

    @app.exception_handler(RateLimited)
    def rate_limited(request: Request, ex: RateLimited) -> JSONResponse:
        return body(429, LIMIT_CODES.get(ex.scope, "rate_limited"), {"Retry-After": str(ex.retry_after_s)})

    @app.exception_handler(Unavailable)
    def unavailable(request: Request, ex: Unavailable) -> JSONResponse:
        return _unavailable()

    @app.exception_handler(LogRefused)
    def log_refused(request: Request, ex: LogRefused) -> JSONResponse:
        return body(503, "save_refused")

    @app.exception_handler(AccountsUnavailable)
    def accounts_unavailable(request: Request, ex: AccountsUnavailable) -> JSONResponse:
        return _unavailable()

    @app.exception_handler(Stale)
    def stale(request: Request, ex: Stale) -> JSONResponse:
        return body(409, "stale")

    @app.exception_handler(LogFull)
    def log_full(request: Request, ex: LogFull) -> JSONResponse:
        return body(422, "log_full")

    @app.exception_handler(Refused)
    def refused(request: Request, ex: Refused) -> JSONResponse:
        return body(422, ex.reason)

    @app.exception_handler(RequestValidationError)
    def invalid(request: Request, ex: RequestValidationError) -> JSONResponse:
        return body(422, "bad_request")

    @app.exception_handler(HTTPException)
    def framework(request: Request, ex: HTTPException) -> JSONResponse:
        """The framework's own: an unknown path (404 `not_found`), a method no route takes (405 `method_not_allowed`), and
        FastAPI's 400 for a body the JSON parser refuses past its syntax check, which is invalid JSON like any other."""
        if ex.status_code == 400:
            return body(422, "bad_request")
        return body(ex.status_code, HTTPStatus(ex.status_code).phrase.lower().replace(" ", "_"), ex.headers)
