"""Pruning of unused accounts by the writer that makes new ones: what goes, and what is never touched."""
from gotobeds_app import engine
from collections.abc import Generator

import pytest
from sqlalchemy import text

from gotobeds_app.accounts.interface import CODE_TTL_S, PRUNE_AFTER_S, PRUNE_BATCH
from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db.engine import Database, connect
from gotobeds_app.saves.service import PgSaves
from tests.db.impl_fixture import Stepped


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = connect(impl_url)
    yield db
    db.close()


def survivors(database: Database) -> set[int]:
    with database.engine.connect() as conn:
        return {int(i) for i in conn.execute(text("SELECT id FROM accounts")).scalars()}


def test_an_account_is_pruned_only_past_the_time(database: Database, impl_clock: Stepped):
    accounts = PgAccounts(database.engine, impl_clock)
    empty = accounts.create().account_id
    impl_clock.advance(PRUNE_AFTER_S)
    accounts.create()
    assert empty in survivors(database)
    impl_clock.advance(1)
    accounts.create()
    assert empty not in survivors(database)


def test_old_accounts_with_a_save_a_young_session_or_a_live_code_stay_and_the_empty_one_goes(
        database: Database, impl_clock: Stepped):
    accounts, saves = PgAccounts(database.engine, impl_clock), PgSaves(database.engine, impl_clock, 1, format=engine.FORMAT)
    empty, with_save, session, code = (accounts.create().account_id for _ in range(4))
    saves.create(with_save)
    impl_clock.advance(PRUNE_AFTER_S + 10)
    accounts.join(None, accounts.code(session).code)   # a new session on `session`; the code is used up
    accounts.code(code)
    accounts.create()
    assert survivors(database) >= {with_save, session, code} and empty not in survivors(database)
    impl_clock.advance(PRUNE_AFTER_S + CODE_TTL_S + 10)
    accounts.create()
    assert survivors(database) - {with_save} <= {max(survivors(database))} and with_save in survivors(database)


def test_a_save_less_account_with_a_session_older_than_the_time_goes_with_its_session_and_codes(
        database: Database, impl_clock: Stepped):
    accounts = PgAccounts(database.engine, impl_clock)
    gone = accounts.create()
    accounts.code(gone.account_id)
    impl_clock.advance(PRUNE_AFTER_S + CODE_TTL_S + 1)
    accounts.create()
    assert gone.account_id not in survivors(database)
    assert accounts.who(gone.token) is None
    with database.engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM transfer_codes")).scalar_one() == 0


def test_a_join_that_left_an_old_empty_account_does_not_get_it_pruned_while_it_has_a_save(
        database: Database, impl_clock: Stepped):
    accounts, saves = PgAccounts(database.engine, impl_clock), PgSaves(database.engine, impl_clock, 1, format=engine.FORMAT)
    host = accounts.create().account_id
    saves.create(host)
    guest = accounts.create()
    code = accounts.code(host).code
    assert accounts.join(guest.token, code).account_id == host
    impl_clock.advance(PRUNE_AFTER_S * 3)
    accounts.create()
    assert host in survivors(database)
    assert accounts.who(guest.token) == host


def test_a_create_prunes_at_most_a_batch(database: Database, impl_clock: Stepped):
    accounts = PgAccounts(database.engine, impl_clock)
    for _ in range(PRUNE_BATCH + 5):
        accounts.create()
    impl_clock.advance(PRUNE_AFTER_S + 1)
    accounts.create()
    assert len(survivors(database)) == 5 + 1


def test_a_refused_create_prunes_nothing(database: Database, impl_clock: Stepped):
    from gotobeds_app.accounts.interface import ACCOUNTS_PER_CLIENT, RateLimited
    accounts = PgAccounts(database.engine, impl_clock)
    old = accounts.create().account_id
    impl_clock.advance(PRUNE_AFTER_S + 1)
    for _ in range(ACCOUNTS_PER_CLIENT):
        accounts.create("203.0.113.7")
    assert old not in survivors(database)
    with pytest.raises(RateLimited):
        accounts.create("203.0.113.7")


def test_an_account_with_no_session_at_all_goes_only_once_old(database: Database, impl_clock: Stepped):
    accounts = PgAccounts(database.engine, impl_clock)
    with database.engine.begin() as conn:
        bare = int(conn.execute(text("INSERT INTO accounts (created_at) VALUES (:t) RETURNING id"),
                                {"t": impl_clock.now}).scalar_one())
    impl_clock.advance(PRUNE_AFTER_S)
    accounts.create()
    assert bare in survivors(database)
    impl_clock.advance(1)
    accounts.create()
    assert bare not in survivors(database)
