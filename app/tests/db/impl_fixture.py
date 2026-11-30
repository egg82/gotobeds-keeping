"""The database the glue tests run against: a template migrated once per run, copied per test. GOTOBEDS_TEST_PG names a
Postgres server (any database on it); unset, every test that asks for `impl_url` skips. Imported by the conftest files
beside the tests that use it."""
import os
import uuid
from collections.abc import Generator
from datetime import datetime, timedelta, timezone

import psycopg
import pytest
from psycopg import sql
from psycopg.conninfo import make_conninfo

from gotobeds_app.db.migrate import migrate


def _admin() -> str:
    url = os.environ.get("GOTOBEDS_TEST_PG")
    if not url:
        pytest.skip("GOTOBEDS_TEST_PG is not set")
    return url


def _run(admin: str, statement: sql.Composed) -> None:
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(statement)


def _drop(admin: str, name: str) -> None:
    _run(admin, sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)").format(sql.Identifier(name)))


@pytest.fixture(scope="session")
def impl_template() -> Generator[tuple[str, str]]:
    admin = _admin()
    name = f"gb_impl_tpl_{uuid.uuid4().hex[:8]}"
    _run(admin, sql.SQL("CREATE DATABASE {}").format(sql.Identifier(name)))
    try:
        migrate(make_conninfo(admin, dbname=name))
        yield admin, name
    finally:
        _drop(admin, name)


@pytest.fixture
def impl_url(impl_template: tuple[str, str]) -> Generator[str]:
    """A fresh migrated database's URL."""
    admin, template = impl_template
    name = f"gb_impl_{uuid.uuid4().hex[:8]}"
    _run(admin, sql.SQL("CREATE DATABASE {} TEMPLATE {}").format(sql.Identifier(name), sql.Identifier(template)))
    try:
        yield make_conninfo(admin, dbname=name)
    finally:
        _drop(admin, name)


class Stepped:
    """A clock that moves only when told to."""

    def __init__(self) -> None:
        self.now = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


@pytest.fixture
def impl_clock() -> Stepped:
    return Stepped()
