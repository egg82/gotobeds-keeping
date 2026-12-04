"""The snapshot a read leaves (`Saves.keep`) on a real database: never ahead of the log, never over a later one, never
for a save a later build wrote, and never at the read's cost: no raise, no lock wait, no write a failover replay would
count as committed."""
from gotobeds_app import engine
import time
from collections.abc import Generator

import psycopg
from psycopg.conninfo import make_conninfo
import pytest
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.pool import NullPool

from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db import failover
from gotobeds_app.db.engine import Database, connect
from gotobeds_app.saves.interface import Command, Snapshot
from gotobeds_app.saves.service import PgSaves
from tests.db.impl_fixture import Stepped

LOG = [Command("x", {}), Command("y", {}), Command("z", {})]


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = connect(impl_url)
    yield db
    db.close()


def _save(database: Database, clock: Stepped, rules: str = "old", snapshot: bool = True) -> tuple[int, int]:
    """A save of LOG that build 1 wrote under `rules` with no checkpoint, and with the snapshot a read under `rules` left
    at the log's end unless told otherwise."""
    account = PgAccounts(database.engine, clock).create().account_id
    saves = PgSaves(database.engine, clock, 1, rules, format=engine.FORMAT)
    save_id = saves.create(account).save_id
    saves.append(account, save_id, 0, LOG)
    if snapshot:
        saves.keep(account, save_id, Snapshot(3, {"by": rules}))
    return account, save_id


def _row(engine: Engine) -> tuple[int, str, str] | None:
    with engine.connect() as conn:
        found = conn.execute(text("SELECT position, rules, state->>'by' FROM save_snapshots")).one_or_none()
    return None if found is None else (found[0], found[1], found[2])


def test_a_kept_snapshot_replaces_another_builds_at_the_same_position_and_is_read_back(database: Database,
                                                                                        impl_clock: Stepped):
    account, save_id = _save(database, impl_clock)
    new = PgSaves(database.engine, impl_clock, 1, "new", format=engine.FORMAT)
    assert new.load(account, save_id).snapshot is None
    new.keep(account, save_id, Snapshot(3, {"by": "new"}))
    assert new.load(account, save_id).snapshot == Snapshot(3, {"by": "new"})


def test_a_kept_snapshot_never_replaces_a_later_one_of_any_rules(database: Database, impl_clock: Stepped):
    account, save_id = _save(database, impl_clock)
    for rules in ("old", "new"):
        PgSaves(database.engine, impl_clock, 1, rules, format=engine.FORMAT).keep(account, save_id, Snapshot(2, {"by": "late read"}))
    assert _row(database.engine) == (3, "old", "old")


def test_a_kept_snapshot_at_the_same_position_under_the_same_rules_writes_nothing(database: Database,
                                                                                  impl_clock: Stepped):
    account, save_id = _save(database, impl_clock)
    PgSaves(database.engine, impl_clock, 1, "old", format=engine.FORMAT).keep(account, save_id, Snapshot(3, {"by": "again"}))
    assert _row(database.engine) == (3, "old", "old")


def test_a_kept_snapshot_moves_one_behind_the_log_forward(database: Database, impl_clock: Stepped):
    account, save_id = _save(database, impl_clock, snapshot=False)
    saves = PgSaves(database.engine, impl_clock, 1, "old", format=engine.FORMAT)
    saves.keep(account, save_id, Snapshot(1, {"by": "first"}))
    saves.keep(account, save_id, Snapshot(3, {"by": "whole"}))
    assert _row(database.engine) == (3, "old", "whole")


@pytest.mark.parametrize("why", ["ahead of the log", "another account", "a later build wrote it"])
def test_nothing_is_kept_ahead_of_the_log_for_another_account_or_for_a_save_a_later_build_wrote(
        database: Database, impl_clock: Stepped, why: str):
    account, save_id = _save(database, impl_clock, snapshot=False)
    position, owner, release = {"ahead of the log": (4, account, 1), "another account": (3, account + 1, 1),
                                "a later build wrote it": (3, account, 0)}[why]
    PgSaves(database.engine, impl_clock, release, "new", format=engine.FORMAT).keep(owner, save_id, Snapshot(position, {"by": "new"}))
    assert _row(database.engine) is None
    PgSaves(database.engine, impl_clock, 1, "new", format=engine.FORMAT).keep(account, save_id, Snapshot(3, {"by": "control"}))
    assert _row(database.engine) == (3, "new", "control")


@pytest.mark.parametrize("held", ["the save's row", "the snapshot's row"])
def test_keeping_never_waits_on_a_command_being_written(database: Database, impl_url: str, impl_clock: Stepped,
                                                        held: str):
    """A first snapshot's foreign key check meets the save's row a command holds; a later one meets the snapshot row the
    command is replacing. Either way the read gives up at once and writes nothing. The reader's connections give up on
    any lock after 2 s of their own, so a keep that waits fails here rather than hangs."""
    account, save_id = _save(database, impl_clock, snapshot=held == "the snapshot's row")
    before = _row(database.engine)
    reader = connect(make_conninfo(impl_url, options="-c lock_timeout=2s"))
    holder = psycopg.connect(impl_url)
    try:
        holder.execute("SELECT 1 FROM saves WHERE id = %s FOR UPDATE", (save_id,))
        if held == "the snapshot's row":
            holder.execute("UPDATE save_snapshots SET position = position WHERE save_id = %s", (save_id,))
        started = time.perf_counter()
        PgSaves(reader.engine, impl_clock, 1, "new", format=engine.FORMAT).keep(account, save_id, Snapshot(3, {"by": "new"}))
        assert time.perf_counter() - started < 1
    finally:
        holder.rollback()
        holder.close()
        reader.close()
    assert _row(database.engine) == before


def test_a_read_only_primary_leaves_the_read_answerable_and_writes_nothing(database: Database, impl_url: str,
                                                                           impl_clock: Stepped):
    account, save_id = _save(database, impl_clock)
    demoted = create_engine("postgresql+psycopg://", poolclass=NullPool, creator=lambda: psycopg.connect(
        impl_url, options="-c default_transaction_read_only=on"))
    saves = PgSaves(demoted, impl_clock, 1, "new", format=engine.FORMAT)
    stored = saves.load(account, save_id)
    saves.keep(account, save_id, Snapshot(3, {"by": "new"}))
    assert stored.info.commands == 3 and _row(database.engine) == (3, "old", "old")
    demoted.dispose()


def test_a_kept_snapshot_is_not_a_write_that_stops_a_failover_replay(database: Database, impl_clock: Stepped):
    account, save_id = _save(database, impl_clock)
    attempt = failover.start_attempt()
    PgSaves(database.engine, impl_clock, 1, "new", format=engine.FORMAT).keep(account, save_id, Snapshot(3, {"by": "new"}))
    assert _row(database.engine) == (3, "new", "new")
    assert not attempt.committed_write
    PgSaves(database.engine, impl_clock, 1, "new", format=engine.FORMAT).append(account, save_id, 3, [Command("w", {})])
    assert attempt.committed_write
