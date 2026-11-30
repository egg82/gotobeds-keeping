from pathlib import Path

import pytest
from fastapi.routing import APIRoute
from fastapi.testclient import TestClient

from gotobeds_app.api import app as api
from gotobeds_app.web import app as web


@pytest.fixture
def bundle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    client = tmp_path / "client"
    client.mkdir()
    for name in web.BUNDLE:
        (client / name).write_text("/* built */")
    monkeypatch.setattr(web, "CLIENT", client)
    monkeypatch.setenv("BUILD_VERSION", "b1")
    return client


def test_the_shell_loads_its_own_builds_bundle_and_keeps_it_for_good(bundle: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("ASSETS_DIR", str(bundle.parent / "no-volume"))
    client = TestClient(web.create_app())
    page = client.get("/")
    assert '/build/b1/game.js' in page.text and "{{build}}" not in page.text
    assert page.headers["x-gotobeds-server"] == "web"
    js = client.get("/build/b1/game.js")
    assert js.status_code == 200 and "immutable" in js.headers["cache-control"]
    assert client.get("/build/other/game.js").status_code == 404
    assert client.get("/webz").status_code == 200
    assert client.get("/assets/anything.png").status_code == 404  # no volume: a plain 404, and the server still starts


def test_the_assets_volume_is_served_revalidated(bundle: Path, monkeypatch: pytest.MonkeyPatch):
    volume = bundle.parent / "assets"
    (volume / "chars").mkdir(parents=True)
    (volume / "chars" / "a.png").write_bytes(b"png")
    monkeypatch.setenv("ASSETS_DIR", str(volume))
    found = TestClient(web.create_app()).get("/assets/chars/a.png")
    assert found.content == b"png" and found.headers["cache-control"] == "public, no-cache"


def test_the_probe_fails_without_a_bundle(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(web, "CLIENT", tmp_path / "missing")
    assert TestClient(web.create_app()).get("/webz").status_code == 503


def test_the_edge_split_sends_every_api_route_to_the_api_and_no_page_route():
    api_paths = [r.path for r in api.create_app().routes if isinstance(r, APIRoute)] + ["/openapi.json"]
    assert "/healthz" in api_paths
    assert all(api.is_server_path(p) for p in api_paths), api_paths
    page_paths = ["/", "/webz", "/build/b1/game.js", "/assets/chars/a.png"]
    assert not any(api.is_server_path(p) for p in page_paths)
