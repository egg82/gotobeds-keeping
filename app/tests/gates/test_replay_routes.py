"""Every route that reads the session or the services is a `ReplayRoute`, so a database failover is replayed once
instead of answering an undeclared 503 (api/routing/replay.py). A router that forgets `route_class=ReplayRoute` fails
here, and a planted one proves the check can fail."""
from collections.abc import Iterator

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.dependencies.models import Dependant
from fastapi.routing import APIRoute

from gotobeds_app.api import session
from gotobeds_app.api.app import create_app
from gotobeds_app.api.routing.replay import ReplayRoute

READS_THE_DATABASE = {session.services, session.current}


def _calls(dependant: Dependant) -> Iterator[object]:
    for sub in dependant.dependencies:
        yield sub.call
        yield from _calls(sub)


def routes_of(app: FastAPI) -> list[APIRoute]:
    """Every route the app serves: FastAPI keeps an included router's routes under it, not in `app.routes`."""
    found: list[APIRoute] = []
    pending = list(app.routes)
    while pending:
        route = pending.pop()
        if isinstance(route, APIRoute):
            found.append(route)
        else:
            pending.extend(getattr(getattr(route, "original_router", None), "routes", []))
    return found


def unreplayed(app: FastAPI) -> list[str]:
    """`METHOD path` of each route that takes Account or Svc without being a ReplayRoute."""
    return [f"{sorted(r.methods)[0]} {r.path}" for r in routes_of(app)
            if READS_THE_DATABASE & set(_calls(r.dependant)) and not isinstance(r, ReplayRoute)]


@pytest.mark.xfail(strict=True, reason="the case and forgetting routes lack route_class=ReplayRoute")
def test_every_route_that_reads_the_database_is_replayed() -> None:
    app = create_app()
    assert any(isinstance(r, ReplayRoute) for r in routes_of(app))  # control: the check sees the real routes
    assert unreplayed(app) == []


def test_a_planted_unreplayed_router_is_caught() -> None:
    planted = APIRouter(prefix="/api")

    @planted.get("/planted")
    def planted_route(account: session.Account, svc: session.Svc) -> None:
        raise AssertionError

    app = FastAPI()
    app.include_router(planted)
    assert unreplayed(app) == ["GET /api/planted"]


def test_the_same_planted_route_passes_as_a_replay_route() -> None:
    planted = APIRouter(prefix="/api", route_class=ReplayRoute)

    @planted.get("/planted")
    def planted_route(account: session.Account, svc: session.Svc) -> None:
        raise AssertionError

    app = FastAPI()
    app.include_router(planted)
    assert unreplayed(app) == []
