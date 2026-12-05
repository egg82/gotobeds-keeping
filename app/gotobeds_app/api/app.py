"""The game API, `python -m gotobeds_app.api`: the composition root. The page is one client of it and decides nothing
(docs/engineering/shipping.md, "Shape: API first, one image, pods split by what scales"). Every route lives under a path
the edge sends here (`SERVER_PREFIXES`, `SERVER_EXACT`); a new kind of path is added to the cluster's HTTPRoute too."""

import logging
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from pydantic import BaseModel

from .. import engine, logs
from ..accounts.achievements import PgAchievements
from ..accounts.service import PgAccounts
from ..build_header import name_every_answer
from ..clock import Clock, system
from ..db.engine import Database, from_env
from ..db.gate import Gate
from ..saves.service import PgSaves
from ..saves.places import PgPlaces
from ..services import Services
from . import accounts_routes, case_routes, errors, play_routes, saves_routes
from .place import routes as place_routes
from .views import achievements, forgetting, page_events
from .origin import OriginCheck
from .routing.declared import strip_default_validation

SERVER_PREFIXES = ("/api/",)
SERVER_EXACT = ("/healthz", "/openapi.json")


class Health(BaseModel):
    status: str
    version: str


def is_server_path(path: str) -> bool:
    return path in SERVER_EXACT or path.startswith(SERVER_PREFIXES)


def wire(database: Database | None, clock: Clock) -> Services:
    """The systems the database backs; the Null Objects when there is none."""
    if database is None:
        return Services()
    key = os.environ.get("GOTOBEDS_JOIN_KEY", "").encode()
    # A missing key still works (hashed unkeyed), so say so where an operator will see it.
    (logs.info if key else logs.warning)(logging.getLogger("gotobeds.api"), "api.join_key", state="set" if key else "missing")
    release = int(os.environ.get("BUILD_RELEASE", "0"))
    rate_key = os.environ.get("GOTOBEDS_RATE_KEY", "").encode()
    (logs.info if rate_key else logs.warning)(logging.getLogger("gotobeds.api"), "api.rate_key",
                                              state="set" if rate_key else "missing")
    return Services(accounts=PgAccounts(database.engine, clock, key, rate_key),
                    saves=PgSaves(database.engine, clock, release, long_loads=Gate(database.pool), format=engine.FORMAT),
                    places=PgPlaces(database.engine),
                    achievements=PgAchievements(database.engine, clock))


def create_app(clock: Clock = system) -> FastAPI:
    """With DATABASE_URL set the app opens its pool now and closes it on shutdown (`app.state.database`)."""
    logs.setup()
    version = os.environ.get("BUILD_VERSION", "dev")
    logs.info(logging.getLogger("gotobeds.api"), "api.start", version=version)
    database = from_env(os.environ)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        yield
        if database is not None:
            database.close()

    app = FastAPI(title="Gotobed's Keeping", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.database = database
    app.state.services = wire(database, clock)
    app.add_middleware(OriginCheck)
    app.add_middleware(logs.RequestClock)
    name_every_answer(app, version, "api")

    @app.get("/healthz", response_model=Health, tags=["ops"])
    def healthz() -> Health:
        return Health(status="ok", version=version)

    errors.install(app)
    strip_default_validation(app)
    app.include_router(accounts_routes.router)
    app.include_router(saves_routes.router)
    app.include_router(play_routes.router)
    app.include_router(place_routes.router)
    app.include_router(case_routes.router)
    app.include_router(forgetting.router)
    app.include_router(achievements.router)
    app.include_router(page_events.router)
    return app
