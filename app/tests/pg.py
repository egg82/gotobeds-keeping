"""Test databases on the Postgres server named by GOTOBEDS_TEST_PG (CI: postgresql://postgres@127.0.0.1/postgres).

The schema is migrated once into a template database named for a hash of the revision files, built under an advisory
lock and renamed into place only when whole. Each test gets its own copy (CREATE DATABASE ... TEMPLATE) and drops it
after, so tests never share rows. Every test that needs a server skips when the variable is unset."""
import hashlib
import importlib
import os
import time
from collections.abc import Generator
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit
from uuid import uuid4

import psycopg
from psycopg import sql

VERSIONS = Path(__file__).resolve().parents[1] / "gotobeds_app" / "db" / "alembic" / "versions"
LOCK_KEY = 0x67627465737473  # held while a template is built or cloned; not the app's own MIGRATE_LOCK

_built: dict[str, str] = {}


class StepClock:
    """A fixed clock that only moves when the test says so. Whole seconds, so Postgres microseconds round-trip."""

    def __init__(self) -> None:
        self.now = datetime(2030, 1, 1, 12, 0, 0, tzinfo=timezone.utc)

    def __call__(self) -> datetime:
        return self.now

    def advance(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)


def load(module: str) -> Any:
    """Imports an implementation module lazily, so collection works before (and type-checking without) it."""
    return importlib.import_module(module)


def server_url() -> str | None:
    return os.environ.get("GOTOBEDS_TEST_PG") or None


def url_for(server: str, database: str) -> str:
    return urlunsplit(urlsplit(server)._replace(path="/" + database))


def revision_hash() -> str:
    files = sorted(VERSIONS.glob("*.py"))
    if not files:
        raise RuntimeError(f"no Alembic revisions under {VERSIONS}: the template would be an empty schema")
    digest = hashlib.sha256()
    for f in files:
        digest.update(f.name.encode() + b"\0" + f.read_bytes() + b"\0")
    return digest.hexdigest()[:16]


def _exists(conn: psycopg.Connection[Any], name: str) -> bool:
    return conn.execute("select 1 from pg_database where datname = %s", (name,)).fetchone() is not None


def _drop(conn: psycopg.Connection[Any], name: str) -> None:
    conn.execute(sql.SQL("drop database if exists {} with (force)").format(sql.Identifier(name)))


def _build_template(server: str, conn: psycopg.Connection[Any], name: str) -> None:
    build = f"{name}_build_{os.getpid()}"
    _drop(conn, build)
    conn.execute(sql.SQL("create database {}").format(sql.Identifier(build)))
    try:
        load("gotobeds_app.db.migrate").migrate(url_for(server, build))
        conn.execute("select pg_terminate_backend(pid) from pg_stat_activity "
                     "where datname = %s and pid <> pg_backend_pid()", (build,))
        conn.execute(sql.SQL("alter database {} rename to {}").format(sql.Identifier(build), sql.Identifier(name)))
    except BaseException:
        _drop(conn, build)
        raise


@contextmanager
def fresh_database(server: str) -> Generator[str]:
    """The URL of a new database holding the migrated schema and no rows, dropped on exit."""
    name = f"gb_tpl_{revision_hash()}"
    copy = f"gb_t_{uuid4().hex[:16]}"
    with psycopg.connect(url_for(server, "postgres"), autocommit=True) as conn:
        conn.execute("select pg_advisory_lock(%s)", (LOCK_KEY,))
        try:
            if name not in _built or not _exists(conn, name):
                if not _exists(conn, name):
                    _build_template(server, conn, name)
                _built[name] = name
            conn.execute(sql.SQL("create database {} template {}").format(sql.Identifier(copy), sql.Identifier(name)))
        finally:
            conn.execute("select pg_advisory_unlock(%s)", (LOCK_KEY,))
        try:
            yield url_for(server, copy)
        finally:
            _drop(conn, copy)



def wait_until_blocked(url: str, timeout: float = 5.0) -> None:
    """Return once some backend of the database `url` names is waiting on a lock, so a test asserts what a blocked writer
    has not yet done at the moment it is blocked, not after a guessed pause. Fails if none blocks within `timeout`."""
    deadline = time.monotonic() + timeout
    with psycopg.connect(url, autocommit=True) as conn:
        while time.monotonic() < deadline:
            row = conn.execute("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' "
                               "AND datname = current_database()").fetchone()
            if row is not None and row[0] > 0:
                return
            time.sleep(0.005)
    raise AssertionError("no backend came to wait on a lock")
