"""Bringing a database's schema to the newest Alembic revision (alembic/versions), run by the pod's migrate init
container before the app starts.

Everything happens in one transaction that first takes MIGRATE_LOCK, so two pods starting at once take turns and a
revision that fails leaves the database as it was (Postgres DDL is transactional). A database that does not sort text
by byte is refused before anything is applied. A database already past this build's revisions (a rollback to an older
image) is left as it is: the schema is expand-then-contract (docs/engineering/writing-code.md, "Rules from day one"), so
the older build runs on it. A revision waits at most LOCK_TIMEOUT_S for a table's lock, so a long reader fails the
migrate (and the init container retries) instead of every query queueing behind it."""

import logging
import time
from pathlib import Path

import psycopg
from alembic import command
from alembic.config import Config
from alembic.runtime.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import Connection, create_engine, text
from sqlalchemy.pool import NullPool

from .. import logs

log = logging.getLogger("gotobeds.migrate")

SCRIPTS = Path(__file__).with_name("alembic")
MIGRATE_LOCK = 0x676F7462   # 'gotb'
BYTE_ORDER = ("C", "POSIX")
LOCK_TIMEOUT_S = 5.0


class WrongCollation(RuntimeError):
    """The database sorts text by a locale's rules; the schema assumes byte order."""


def _config(conn: Connection, scripts: Path) -> Config:
    cfg = Config()
    cfg.set_main_option("script_location", str(scripts))
    cfg.attributes["connection"] = conn
    return cfg


def _check_collation(conn: Connection) -> None:
    row = conn.execute(text(
        "SELECT datcollate, datctype FROM pg_database WHERE datname = current_database()")).one()
    if row.datcollate not in BYTE_ORDER or row.datctype not in BYTE_ORDER:
        raise WrongCollation(f"collation {row.datcollate}, ctype {row.datctype}; create the database with LOCALE 'C'")


def migrate(url: str, scripts: Path = SCRIPTS, lock_timeout_s: float = LOCK_TIMEOUT_S) -> None:
    """The database at `url` brought to the head of `scripts`, or left as it is when it is ahead of them."""
    t0 = time.monotonic()
    engine = create_engine("postgresql+psycopg://", creator=lambda: psycopg.connect(url), poolclass=NullPool)
    directory = ScriptDirectory(str(scripts))
    try:
        with engine.begin() as conn:
            conn.execute(text("SELECT pg_advisory_xact_lock(:k)"), {"k": MIGRATE_LOCK})
            _check_collation(conn)
            was = MigrationContext.configure(conn).get_current_revision()
            logs.info(log, "migrate.start", was=was or "none")
            if was is not None and was not in {r.revision for r in directory.walk_revisions()}:
                logs.info(log, "migrate.ahead", revision=was, head=directory.get_current_head() or "none")
                return
            conn.execute(text(f"SET LOCAL lock_timeout = '{int(lock_timeout_s * 1000)}ms'"))
            command.upgrade(_config(conn, scripts), "head")
            now = MigrationContext.configure(conn).get_current_revision()
    except Exception:
        log.error("migrate.failed", extra={"fields": {}}, exc_info=True)   # the type chain and frames, never a message
        raise
    finally:
        engine.dispose()
    logs.info(log, "migrate.done", was=was or "none", revision=now or "none", ms=int((time.monotonic() - t0) * 1000))
