"""The game API, `python -m gotobeds_app.api`: the composition root. The page is one client of it and decides nothing
(docs/engineering.md, "Shape: API first, one image, pods split by what scales"). Every route lives under a path the
edge sends here (`SERVER_PREFIXES`, `SERVER_EXACT`); a new kind of path is added to the cluster's HTTPRoute too."""

import logging
import os

from fastapi import FastAPI
from pydantic import BaseModel

from .. import logs
from ..build_header import name_every_answer

SERVER_PREFIXES = ("/api/",)
SERVER_EXACT = ("/healthz", "/openapi.json")


class Health(BaseModel):
    status: str
    version: str


def is_server_path(path: str) -> bool:
    return path in SERVER_EXACT or path.startswith(SERVER_PREFIXES)


def create_app() -> FastAPI:
    logs.setup()
    version = os.environ.get("BUILD_VERSION", "dev")
    logs.info(logging.getLogger("gotobeds.api"), "api.start", version=version)
    app = FastAPI(title="Gotobed's Keeping", docs_url=None, redoc_url=None)
    app.add_middleware(logs.RequestClock)
    name_every_answer(app, version, "api")

    @app.get("/healthz", response_model=Health, tags=["ops"])
    def healthz() -> Health:
        return Health(status="ok", version=version)

    return app
