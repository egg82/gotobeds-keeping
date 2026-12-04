"""The route class replays a failover once, or answers 503 (api/routing/replay.py), against a real database and a real
read-only primary."""
from gotobeds_app import engine
from collections.abc import Generator

import psycopg
import pytest
from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient
from psycopg import errors, sql
from sqlalchemy import text

from gotobeds_app.api import errors as api_errors
from gotobeds_app.api.routing.replay import ReplayRoute
from gotobeds_app.db import unit
from gotobeds_app.db.engine import Database, connect
from gotobeds_app.saves.interface import Info
from gotobeds_app.saves.service import PgSaves
from tests.db.impl_fixture import Stepped

Calls = list[str]


def quick(url: str) -> Database:
    """A pool opened within the usual budget, whose checkouts then give up within 0.3 s: opening under a loaded CI runner
    can take longer than that."""
    db = connect(url)
    db.pool.timeout = 0.3
    return db


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = quick(impl_url)
    yield db
    db.close()


def build(db: Database, calls: Calls, failures: list[str]) -> TestClient:
    """A route per scenario; each raises the failover `failures` names, in order, then answers."""
    router = APIRouter(route_class=ReplayRoute)

    @router.get("/api/read")
    def read() -> dict[str, int]:
        calls.append("read")
        with unit.read(db.engine) as conn:
            conn.execute(text("SELECT 1"))
        if failures and failures.pop(0) == "readonly":
            raise errors.ReadOnlySqlTransaction("read-only")
        return {"n": len(calls)}

    @router.post("/api/write")
    def write() -> dict[str, int]:
        calls.append("write")
        with unit.begin(db.engine) as conn:
            conn.execute(text("INSERT INTO accounts (created_at) VALUES ('2026-01-01T00:00:00Z')"))
        raise psycopg.OperationalError("the COMMIT's answer was lost")

    @router.post("/api/write_one")
    def write_one() -> dict[str, int]:
        calls.append("write_one")
        with unit.write_one(db.engine) as conn:
            conn.execute(text("INSERT INTO accounts (created_at) VALUES ('2026-01-01T00:00:00Z')"))
            raise psycopg.OperationalError("the statement's answer was lost")

    @router.get("/api/other")
    def other() -> None:
        calls.append("other")
        raise ValueError("a bug, not a failover")

    app = FastAPI()
    api_errors.install(app)
    app.include_router(router)
    return TestClient(app, raise_server_exceptions=False)


def test_a_failover_is_replayed_once(impl_url: str, database: Database):
    calls: Calls = []
    client = build(database, calls, ["readonly"])
    assert client.get("/api/read").status_code == 200
    assert calls == ["read", "read"]


def test_a_second_failover_is_a_503_with_retry_after(database: Database):
    calls: Calls = []
    response = build(database, calls, ["readonly", "readonly", "readonly"]).get("/api/read")
    assert (response.status_code, response.json(), response.headers["retry-after"]) == (
        503, {"error": "save_unavailable"}, "5")
    assert calls == ["read", "read"]


@pytest.mark.parametrize("route", ["write", "write_one"])
def test_a_write_that_reached_commit_is_not_replayed(database: Database, route: str):
    """`write_one`'s statement commits as it runs, so once sent it counts as reaching COMMIT, with no COMMIT to send."""
    calls: Calls = []
    response = build(database, calls, []).post(f"/api/{route}")
    assert response.status_code == 503 and calls == [route]
    with database.engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM accounts")).scalar_one() == 1


def test_another_error_is_not_a_failover(database: Database):
    calls: Calls = []
    assert build(database, calls, []).get("/api/other").status_code == 500
    assert calls == ["other"]


def test_a_read_only_primary_answers_503_and_the_pool_recovers(impl_url: str, impl_clock: Stepped):
    admin = psycopg.connect(impl_url, autocommit=True)
    name = admin.execute("SELECT current_database()").fetchone()
    assert name is not None
    admin.execute(sql.SQL("ALTER DATABASE {} SET default_transaction_read_only = on").format(sql.Identifier(name[0])))
    db = quick(impl_url)
    try:
        saves = PgSaves(db.engine, impl_clock, 0, format=engine.FORMAT)
        calls: Calls = []
        router = APIRouter(route_class=ReplayRoute)

        @router.get("/api/saves")
        def listing() -> list[Info]:
            calls.append("list")
            return saves.list(1)

        app = FastAPI()
        api_errors.install(app)
        app.include_router(router)
        response = TestClient(app, raise_server_exceptions=False).get("/api/saves")
        assert (response.status_code, response.json()) == (503, {"error": "save_unavailable"})
        assert calls == ["list"]   # the pool spent its whole budget: no replay
        admin.execute(sql.SQL("ALTER DATABASE {} RESET default_transaction_read_only").format(sql.Identifier(name[0])))
        assert saves.list(1) == []
    finally:
        db.close()
        admin.close()
