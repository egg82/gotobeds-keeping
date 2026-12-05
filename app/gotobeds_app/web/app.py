"""The web pods' server, `python -m gotobeds_app.web`: the page shell, its bundle and the assets volume, nothing else.
Every server path goes to the api at the edge (`gotobeds_app.api.app.SERVER_PREFIXES`), so this process needs no
database or secret, and the page still loads while the api is down. It is the only workload that mounts the assets
volume (docs/engineering/shipping.md, "Assets")."""

import logging
import os
from pathlib import Path

from fastapi import FastAPI, Response
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from starlette.types import Scope

from .. import logs
from ..build_header import name_every_answer

HERE = Path(__file__).parent.parent
INDEX = (HERE / "static" / "index.html").read_text()  # {{build}}: the build whose bundle it loads
CLIENT = HERE / "build" / "client"  # the bundled page (app/client/), copied in by the Containerfile; absent locally
BUNDLE = ("game.js", "game.css")


class CachedFiles(StaticFiles):
    """Static files with one Cache-Control on every 200 and 304."""

    def __init__(self, *, directory: Path, cache: str) -> None:
        super().__init__(directory=directory)
        self.cache = cache

    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        if response.status_code in (200, 304):
            response.headers["Cache-Control"] = self.cache
        return response


def assets_dir() -> Path:
    return Path(os.environ.get("ASSETS_DIR", "/assets"))


def bundle_present() -> bool:
    return all((CLIENT / name).is_file() and (CLIENT / name).stat().st_size > 0 for name in BUNDLE)


def create_app() -> FastAPI:
    logs.setup()
    log = logging.getLogger("gotobeds.web")
    version = os.environ.get("BUILD_VERSION", "dev")
    assets = assets_dir()
    logs.info(log, "web.start", version=version, bundle=bundle_present(), assets="present" if assets.is_dir() else "missing")
    app = FastAPI(title="Gotobed's Keeping (page)", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(logs.RequestClock)
    name_every_answer(app, version, "web")
    front = INDEX.replace("{{build}}", version)

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def index() -> str:
        return front

    @app.get("/webz", include_in_schema=False)
    def webz(response: Response) -> None:
        """The probe: this image's own bundle is there. Never reads the assets volume, so a stalled volume cannot mark
        every pod unready."""
        if not bundle_present():
            response.status_code = 503

    if CLIENT.is_dir():
        # At a path naming its build, so a page from one build never runs another's bundle mid-deploy; the files under
        # it never change, so a browser keeps them for good.
        app.mount(f"/build/{version}", CachedFiles(directory=CLIENT, cache="public, max-age=31536000, immutable"))
    # The bought art, on the pods' read-only volume, never in the image or git. Replaced under the same names on a
    # reseed, so revalidated by ETag. Without the volume /assets/* is a plain 404 and the page draws its empty state.
    if assets.is_dir():
        app.mount("/assets", CachedFiles(directory=assets, cache="public, no-cache"))
    return app
