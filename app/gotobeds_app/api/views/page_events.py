"""The page's playthrough reports (`POST /api/page-events`), each written as one log line and nothing else: no database,
no session read. The schema and its limits are `trace/events.py`; the page sends from `app/client/src/telemetry.ts`."""

import logging
from collections.abc import AsyncIterator, Callable, Coroutine
from typing import Any

from fastapi import APIRouter, Request, Response
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from starlette.types import Message

from ... import logs
from ...trace.events import EVENT, MAX_BODY, PageEvent, fields_of
from ..errors import ErrorBody

log = logging.getLogger("gotobeds.page")
Handler = Callable[[Request], Coroutine[Any, Any, Response]]


def _too_large() -> Response:
    return JSONResponse({"error": "too_large"}, status_code=413)


async def _capped(chunks: AsyncIterator[bytes], limit: int) -> bytes | None:
    """The whole body, or None as soon as it passes `limit` bytes."""
    body = b""
    async for chunk in chunks:
        body += chunk
        if len(body) > limit:
            return None
    return body


class CappedRoute(APIRoute):
    """Refuses a body over MAX_BODY with 413 before it is parsed, reading no further than the limit."""

    def get_route_handler(self) -> Handler:
        original = super().get_route_handler()

        async def handler(request: Request) -> Response:
            declared = request.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > MAX_BODY:
                return _too_large()
            body = await _capped(request.stream(), MAX_BODY)
            if body is None:
                return _too_large()

            async def replay() -> Message:
                return {"type": "http.request", "body": body, "more_body": False}

            return await original(Request(request.scope, replay))

        return handler


router = APIRouter(prefix="/api", route_class=CappedRoute, tags=["ops"])


@router.post("/page-events", status_code=204, responses={413: {"model": ErrorBody}, 422: {"model": ErrorBody}})
def post_page_event(event: PageEvent) -> None:
    """Logs one report. An unknown kind or a field outside its limits is refused (422) and not logged; a field the
    schema does not name is dropped."""
    logs.info(log, EVENT, **fields_of(event))
