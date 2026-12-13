"""PgSaves and PgAccounts on a real database: the paths the routes do not reach yet (append, a newer build) and what is
stored. The full behaviour is the contract suites'."""
from gotobeds_app import engine
import hashlib
import logging
import threading
from collections.abc import Generator

import pytest
from sqlalchemy import text

from gotobeds_app.accounts.interface import CODE_TTL_S, BadCode
from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db.engine import Database, connect
from gotobeds_app.saves.interface import Command, NotFound, Stale, Unavailable
from gotobeds_app.saves.service import PgSaves
from tests import pg
from tests.db.impl_fixture import Stepped


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = connect(impl_url)
    yield db
    db.close()


def scalar(db: Database, sql: str) -> object:
    with db.engine.connect() as conn:
        return conn.execute(text(sql)).scalar_one()


def test_append_extends_the_log_forward_only_and_stamps_the_save(database: Database, impl_clock: Stepped):
    saves, accounts = PgSaves(database.engine, impl_clock, 3, format=engine.FORMAT), PgAccounts(database.engine, impl_clock)
    account = accounts.create().account_id
    made = saves.create(account)
    impl_clock.advance(60)
    info = saves.append(account, made.save_id, 0, [Command("a", {"n": 1}), Command("b", {})])
    assert (info.commands, info.updated_at, info.created_at) == (2, impl_clock.now, made.created_at)
    with pytest.raises(Stale) as stale:
        saves.append(account, made.save_id, 0, [Command("c", {})])
    assert stale.value.commands == 2
    stored = saves.load(account, made.save_id)
    assert [(c.kind, c.payload) for c in stored.tail] == [("a", {"n": 1}), ("b", {})]
    assert 0 <= stored.seed < 2**63 and scalar(database, "SELECT release FROM saves") == 3
    with pytest.raises(NotFound):
        saves.append(account + 1, made.save_id, 2, [Command("c", {})])


def test_append_waits_for_the_save_row_lock_then_sees_the_count_that_row_ended_at(database: Database, impl_url: str,
                                                                                impl_clock: Stepped):
    saves, accounts = PgSaves(database.engine, impl_clock, 1, format=engine.FORMAT), PgAccounts(database.engine, impl_clock)
    account = accounts.create().account_id
    save_id = saves.create(account).save_id
    outcome: list[object] = []

    def write() -> None:
        try:
            outcome.append(saves.append(account, save_id, 0, [Command("x", {})]))
        except Stale as stale:
            outcome.append(stale)

    with database.engine.begin() as holder:
        holder.execute(text("SELECT id FROM saves WHERE id = :i FOR UPDATE"), {"i": save_id})
        holder.execute(text("INSERT INTO save_commands VALUES (:i, 0, 'other', '{}')"), {"i": save_id})
        holder.execute(text("UPDATE saves SET commands = 1 WHERE id = :i"), {"i": save_id})
        writer = threading.Thread(target=write)
        writer.start()
        pg.wait_until_blocked(impl_url)
        assert writer.is_alive() and outcome == []
    writer.join(3)
    assert len(outcome) == 1 and isinstance(outcome[0], Stale) and outcome[0].commands == 1


def test_an_older_build_neither_reads_nor_writes_what_a_newer_one_wrote(database: Database, impl_clock: Stepped):
    accounts = PgAccounts(database.engine, impl_clock)
    account = accounts.create().account_id
    new, old = PgSaves(database.engine, impl_clock, 2, format=engine.FORMAT), PgSaves(database.engine, impl_clock, 1, format=engine.FORMAT)
    save_id = old.create(account).save_id
    new.append(account, save_id, 0, [Command("x", {})])
    for call in (lambda: old.load(account, save_id), lambda: old.append(account, save_id, 1, [Command("y", {})])):
        with pytest.raises(Unavailable) as refused:
            call()
        assert refused.value.reason == "newer_build"
    assert [i.commands for i in old.list(account)] == [1]
    assert scalar(database, "SELECT count(*) FROM save_commands") == 1
    old.delete(account, save_id)


def test_a_save_refused_for_a_newer_release_logs_one_line_of_ids_and_releases(
        database: Database, impl_clock: Stepped, caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.INFO, logger="gotobeds.saves")
    account = PgAccounts(database.engine, impl_clock).create().account_id
    old = PgSaves(database.engine, impl_clock, 1, format=engine.FORMAT)
    save_id = old.create(account).save_id
    PgSaves(database.engine, impl_clock, 1749, format=engine.FORMAT).append(account, save_id, 0, [Command("x", {})])
    caplog.clear()
    with pytest.raises(Unavailable):
        old.load(account, save_id)
    assert [(r.levelname, r.msg, dict(getattr(r, "fields"))) for r in caplog.records] == [
        ("WARNING", "save.refused", {"save": save_id, "stored_release": 1749, "release": 1, "reason": "newer_build"})]


def test_tokens_and_codes_are_stored_only_as_hashes(database: Database, impl_clock: Stepped):
    accounts = PgAccounts(database.engine, impl_clock, join_key=b"key")
    made = accounts.create()
    code = accounts.code(made.account_id)
    assert scalar(database, "SELECT token_hash FROM sessions") == hashlib.sha256(made.token.encode()).digest()
    stored = scalar(database, "SELECT code_hash FROM transfer_codes")
    assert isinstance(stored, bytes) and len(stored) == 32 and code.code.replace("-", "").encode() not in stored
    with pytest.raises(BadCode):
        PgAccounts(database.engine, impl_clock, join_key=b"other").join(None, code.code)
    assert PgAccounts(database.engine, impl_clock, join_key=b"key").join(None, code.code).moved == 0


def test_the_code_writer_deletes_expired_and_used_codes(database: Database, impl_clock: Stepped):
    accounts = PgAccounts(database.engine, impl_clock)
    first, second = accounts.create().account_id, accounts.create().account_id
    old = accounts.code(first)
    impl_clock.advance(CODE_TTL_S + 1)
    with pytest.raises(BadCode):
        accounts.join(None, old.code)
    assert scalar(database, "SELECT count(*) FROM transfer_codes") == 1   # expired, not yet swept
    used = accounts.code(second)
    assert scalar(database, "SELECT count(*) FROM transfer_codes") == 1   # the insert swept the expired one
    accounts.join(None, used.code)
    assert scalar(database, "SELECT count(*) FROM transfer_codes") == 0
    again = accounts.code(first)
    replaced = accounts.code(first)
    with pytest.raises(BadCode):
        accounts.join(None, again.code)
    assert accounts.join(None, replaced.code).account_id == first
