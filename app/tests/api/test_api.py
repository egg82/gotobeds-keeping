import pytest
from fastapi.testclient import TestClient

from gotobeds_app.api.app import create_app


def test_healthz_and_every_answer_names_its_build(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("BUILD_VERSION", "abc123")
    app = create_app()

    @app.get("/api/boom")
    def boom() -> None:
        raise RuntimeError("unhandled")

    client = TestClient(app, raise_server_exceptions=False)
    ok = client.get("/healthz")
    assert ok.json() == {"status": "ok", "version": "abc123"}
    for response in (ok, client.get("/api/nothing-here"), client.get("/api/boom")):
        assert response.headers["x-gotobeds-build"] == "abc123", response.status_code
        assert response.headers["x-gotobeds-server"] == "api"
    assert client.get("/api/boom").status_code == 500
