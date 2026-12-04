"""Each committed command's time on a real database: stamped by the app's clock as it is written, logged with the
seconds since the save's previous command, and NULL, never guessed, for a row written before the column existed."""
from gotobeds_app import engine
import logging
import shutil
from datetime import datetime
from pathlib import Path

import psycopg
import pytest

from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db import migrate as migrate_module
from gotobeds_app.db import saves as rows
from gotobeds_app.db.engine import connect
from gotobeds_app.db.migrate import migrate
from gotobeds_app.saves.interface import Command
from gotobeds_app.saves.service import PgSaves
from tests.db.impl_fixture import Stepped


def _lines(caplog: pytest.LogCaptureFixture) -> list[dict[str, object]]:
    return [dict(getattr(r, "fields")) for r in caplog.records if r.msg == "save.command"]


def _times(url: str, save_id: int) -> list[datetime | None]:
    db = connect(url)
    try:
        with db.engine.connect() as conn:
            found = rows.timed_log(conn, save_id)
    finally:
        db.close()
    assert found is not None
    return [c.committed_at for c in found[1]]


def test_each_command_is_stamped_by_the_clock_and_logged_with_the_gap_since_the_last(
        impl_url: str, impl_clock: Stepped, caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.INFO, logger="gotobeds.saves")
    db = connect(impl_url)
    saves = PgSaves(db.engine, impl_clock, 1, "a", format=engine.FORMAT)
    account = PgAccounts(db.engine, impl_clock).create().account_id
    save_id = saves.create(account).save_id
    first = impl_clock.now
    saves.append(account, save_id, 0, [Command("wait", {"hours": 1})])
    impl_clock.advance(90)
    saves.append(account, save_id, 1, [Command("next", {}), Command("end_slot", {})])
    db.close()
    assert _times(impl_url, save_id) == [first, impl_clock.now, impl_clock.now]
    assert _lines(caplog) == [
        {"save": save_id, "position": 0, "kind": "wait", "beat": None, "seconds_since": None},
        {"save": save_id, "position": 1, "kind": "next", "beat": None, "seconds_since": 90.0},
        {"save": save_id, "position": 2, "kind": "end_slot", "beat": None, "seconds_since": 0.0},
    ]


def test_a_command_written_before_the_column_reads_null_and_the_next_gap_is_left_out(
        impl_url: str, impl_clock: Stepped, tmp_path: Path, caplog: pytest.LogCaptureFixture):
    before = tmp_path / "alembic"
    shutil.copytree(migrate_module.SCRIPTS, before, ignore=shutil.ignore_patterns("__pycache__"))
    for later in before.glob("versions/*.py"):
        if later.name >= "0007":
            later.unlink()
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS daily_tries, save_places, save_checkpoints; DROP TABLE achievements, tries, save_snapshots, save_commands, saves, transfer_codes, sessions, accounts, alembic_version")
    migrate(impl_url, scripts=before)
    with psycopg.connect(impl_url, autocommit=True) as conn:
        account = conn.execute("INSERT INTO accounts (created_at) VALUES (now()) RETURNING id").fetchone()
        assert account is not None
        save = conn.execute("INSERT INTO saves (account_id, seed, created_at, updated_at, commands, release, number) "
                            "VALUES (%s, 1, now(), now(), 1, 1, 1) RETURNING id", (account[0],)).fetchone()
        assert save is not None
        conn.execute("INSERT INTO save_commands (save_id, position, kind, payload) VALUES (%s, 0, 'wait', '{\"hours\": 1}')",
                     (save[0],))
    migrate(impl_url)
    caplog.set_level(logging.INFO, logger="gotobeds.saves")
    db = connect(impl_url)
    PgSaves(db.engine, impl_clock, 1, "a", format=engine.FORMAT).append(account[0], save[0], 1, [Command("next", {})])
    db.close()
    assert _times(impl_url, save[0]) == [None, impl_clock.now]
    assert _lines(caplog) == [{"save": save[0], "position": 1, "kind": "next", "beat": None, "seconds_since": None}]
