import os

os.environ["GOTOBEDS_STRICT_FILLS"] = "1"
pytest_plugins = ["tests.time_gate", "tests.nightly", "pytester"]
from collections.abc import Callable, Iterator

import pytest
from fastapi.testclient import TestClient

from gotobeds_app.api.app import create_app
from tests import pg
from tests.saves_contract.world import World, fake_world, pg_world


# Database fixtures (tests/pg.py): skip when GOTOBEDS_TEST_PG names no server.
@pytest.fixture
def db_url() -> Iterator[str]:
    server = pg.server_url()
    if server is None:
        pytest.skip("GOTOBEDS_TEST_PG is not set")
    with pg.fresh_database(server) as url:
        yield url


@pytest.fixture
def clock() -> pg.StepClock:
    return pg.StepClock()


@pytest.fixture(params=["pg", "fake"])
def world(request: pytest.FixtureRequest, clock: pg.StepClock) -> Iterator[World]:
    """The same contract tests over Postgres and over the in-memory fake (which proves they can fail)."""
    if request.param == "fake":
        yield fake_world(clock)
        return
    closers: list[Callable[[], None]] = []
    try:
        yield pg_world(request.getfixturevalue("db_url"), clock, closers)
    finally:
        for close in closers:
            close()


@pytest.fixture
def make_client(db_url: str, monkeypatch: pytest.MonkeyPatch) -> Iterator[Callable[[int], TestClient]]:
    """New API clients over the test database, each with its own cookie jar, at the given BUILD_RELEASE."""
    monkeypatch.setenv("DATABASE_URL", db_url)
    opened: list[TestClient] = []

    def make(release: int = 1) -> TestClient:
        monkeypatch.setenv("BUILD_RELEASE", str(release))
        client = TestClient(create_app(), base_url="https://testserver")
        opened.append(client.__enter__())
        return client

    yield make
    for client in opened:
        client.__exit__(None, None, None)
