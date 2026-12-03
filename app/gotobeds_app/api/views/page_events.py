"""The page's playthrough reports (`POST /api/page-events`), each written as one log line and nothing else: no database,
no session read. The schema and its limits are `trace/events.py`; the page sends from `app/client/src/telemetry.ts`."""

import logging

from fastapi import APIRouter

from ... import logs
from ...trace.events import EVENT, MAX_BODY, PageEvent, fields_of
from ..routing.body_cap import CappedRoute
from ..errors import ErrorBody

log = logging.getLogger("gotobeds.page")


class PageEventRoute(CappedRoute):
    limit = MAX_BODY


router = APIRouter(prefix="/api", route_class=PageEventRoute, tags=["ops"])


@router.post("/page-events", status_code=204, responses={422: {"model": ErrorBody}})
def post_page_event(event: PageEvent) -> None:
    """Logs one report. An unknown kind or a field outside its limits is refused (422) and not logged; a field the
    schema does not name is dropped."""
    logs.info(log, EVENT, **fields_of(event))
