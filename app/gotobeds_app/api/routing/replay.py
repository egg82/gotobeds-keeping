"""A request that meets a failover runs again, once, when that cannot apply it twice (db/failover.py); otherwise, or when
the second run meets one too, it is answered 503 `save_unavailable` with Retry-After. The second run takes a new
checkout (db/unit.py), and the connection that failed is not lent again: the pool's check (db/writable.py) refuses a
read-only one, and a dropped one never goes back. The body is read once and kept by the request, so a second run sees
what the first did. Rejected: a retry at each transaction (a request spans several, and a retry there cannot know what an
earlier one committed); an ASGI middleware (it sees no route, and would have to rebuild the body)."""
import logging
import time
from collections.abc import Callable, Coroutine
from typing import Any

from fastapi import Request, Response

from ... import logs
from ...db import failover, unit
from ...saves.interface import Unavailable
from ..errors import ErrorBody
from .body_cap import CappedRoute

log = logging.getLogger("gotobeds.db")
Handler = Callable[[Request], Coroutine[Any, Any, Response]]


class _Replay(Exception):
    """The first run met a failover that is safe to run again."""


async def once(handler: Handler, request: Request) -> Response:
    """`handler`'s answer; its errors, a failover aside, as they are."""
    try:
        return await _attempt(handler, request, may_replay=True)
    except _Replay:
        return await _attempt(handler, request, may_replay=False)


async def _attempt(handler: Handler, request: Request, may_replay: bool) -> Response:
    attempt = failover.start_attempt()
    started = time.perf_counter()
    with unit.scope():
        try:
            return await handler(request)
        except Exception as ex:
            failure = failover.classify(ex)
            if failure is None:
                raise
            unit.discard()
            replay = may_replay and failover.replayable(attempt, failure)
            logs.warning(log, "db.failover", kind=failure.kind, sqlstate=failure.sqlstate, replayed=replay,
                         ms=int((time.perf_counter() - started) * 1000))
            if replay:
                raise _Replay from ex
            raise Unavailable("database") from ex


class ReplayRoute(CappedRoute):
    """The route class of every route that touches the database: the body is capped (body_cap.py) and read once, then
    the handler runs under `once`. It documents the 503 a second failover answers."""

    def __init__(self, path: str, endpoint: Callable[..., Any], **kwargs: Any) -> None:
        kwargs["responses"] = {503: {"model": ErrorBody}, **(kwargs.get("responses") or {})}
        super().__init__(path, endpoint, **kwargs)

    async def run(self, handler: Handler, request: Request) -> Response:
        return await once(handler, request)
