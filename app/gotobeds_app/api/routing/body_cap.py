"""The cap on a write's request body, counted on the streamed bytes before anything parses it. FastAPI reads and parses a whole
body before a dependency runs, so an uncapped write route lets one anonymous upload of many tiny objects (about 27 times
its size once parsed) exhaust the pod. The largest body the page sends is 372 bytes (the jar shelf's `seen` list; a
command is under 150); MAX_BODY is sized so that cap x parse amplification x the 40 handler threads stays near 17 MB."""

from collections.abc import AsyncIterator, Callable, Coroutine
from typing import Any

from fastapi import Request, Response
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.types import Message

from ..errors import ErrorBody
from ..origin import PREFIX, WRITES
from .declared import can_fail_validation

MAX_BODY = 16 * 1024
Handler = Callable[[Request], Coroutine[Any, Any, Response]]


def too_large() -> Response:
    return JSONResponse({"error": "too_large"}, status_code=413)


async def _capped(chunks: AsyncIterator[bytes], limit: int) -> bytes | None:
    """The whole body, or None as soon as it passes `limit` bytes."""
    body = b""
    async for chunk in chunks:
        body += chunk
        if len(body) > limit:
            return None
    return body


async def within(request: Request, limit: int) -> Request | Response:
    """`request` carrying the body it read, or the 413 answer when the body passes `limit`."""
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limit:
        return too_large()
    body = await _capped(request.stream(), limit)
    if body is None:
        return too_large()

    async def replay() -> Message:
        return {"type": "http.request", "body": body, "more_body": False}

    return Request(request.scope, replay)


class CappedRoute(APIRoute):
    """A route whose write body is refused with 413 once it passes `limit` bytes. No GET route takes a body, so a GET is
    not capped. A write documents the 413, and under /api/ the Origin check's 403 (origin.py); a route that can fail
    validation documents the 422 (declared.py)."""

    limit = MAX_BODY

    def __init__(self, path: str, endpoint: Callable[..., Any], **kwargs: Any) -> None:
        declared: dict[int | str, dict[str, Any]] = kwargs.get("responses") or {}
        if WRITES & {m.upper() for m in kwargs.get("methods") or ()}:
            declared = {413: {"model": ErrorBody}, **declared}
            if path.startswith(PREFIX):
                declared = {403: {"model": ErrorBody}, **declared}
        if can_fail_validation(path, endpoint):
            declared = {422: {"model": ErrorBody}, **declared}
        kwargs["responses"] = declared
        super().__init__(path, endpoint, **kwargs)

    def get_route_handler(self) -> Handler:
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            if request.method not in WRITES:
                return await self.run(original, request)
            capped = await within(request, self.limit)
            return capped if isinstance(capped, Response) else await self.run(original, capped)

        return handler

    async def run(self, handler: Handler, request: Request) -> Response:
        """Answers a request whose body is within the cap; a subclass wraps the handler here."""
        return await handler(request)
