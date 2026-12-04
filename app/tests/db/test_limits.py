"""The limits on new accounts and code guesses, on a real database: counts, windows, trimming, scopes, and what is logged."""
import logging
from collections.abc import Generator

import pytest
from sqlalchemy import text

from gotobeds_app import logs
from gotobeds_app.accounts.interface import (ACCOUNT_WINDOW_S, ACCOUNTS_PER_CLIENT, GUESS_WINDOW_S, GUESSES_PER_CLIENT,
                                             BadCode, RateLimited)
from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db.engine import Database, connect
from tests.db.impl_fixture import Stepped

A, B = "203.0.113.7", "203.0.113.8"


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = connect(impl_url)
    yield db
    db.close()


@pytest.fixture
def accounts(database: Database, impl_clock: Stepped) -> PgAccounts:
    return PgAccounts(database.engine, impl_clock, b"join", b"rate")


def rows(database: Database, kind: str | None = None) -> int:
    with database.engine.connect() as conn:
        q = "SELECT count(*) FROM tries" + ("" if kind is None else f" WHERE kind = '{kind}'")
        return int(conn.execute(text(q)).scalar_one())


def fill(accounts: PgAccounts, client: str) -> None:
    for _ in range(ACCOUNTS_PER_CLIENT):
        accounts.create(client)


def test_a_client_may_make_the_limit_and_the_next_is_refused_with_the_wait(accounts: PgAccounts, impl_clock: Stepped):
    fill(accounts, A)
    impl_clock.advance(100)
    with pytest.raises(RateLimited) as refused:
        accounts.create(A)
    assert (refused.value.scope, refused.value.retry_after_s) == ("new_account", ACCOUNT_WINDOW_S - 100)


def test_a_refused_create_makes_no_account_and_counts_nothing(accounts: PgAccounts, database: Database):
    fill(accounts, A)
    with database.engine.connect() as conn:
        before = conn.execute(text("SELECT count(*) FROM accounts")).scalar_one()
    for _ in range(3):
        with pytest.raises(RateLimited):
            accounts.create(A)
    with database.engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM accounts")).scalar_one() == before
    assert rows(database, "new_account") == ACCOUNTS_PER_CLIENT


def test_the_window_edge_is_exact(accounts: PgAccounts, impl_clock: Stepped):
    fill(accounts, A)
    impl_clock.advance(ACCOUNT_WINDOW_S - 1)
    with pytest.raises(RateLimited) as refused:
        accounts.create(A)
    assert refused.value.retry_after_s == 1
    impl_clock.advance(1)
    accounts.create(A)


def test_clients_are_counted_apart_and_ipv6_by_its_64(accounts: PgAccounts):
    fill(accounts, A)
    accounts.create(B)
    fill(accounts, "2001:db8:1:2::1")
    with pytest.raises(RateLimited):
        accounts.create("2001:db8:1:2:ffff::9")
    accounts.create("2001:db8:1:3::1")
    fill(accounts, "198.51.100.1")
    with pytest.raises(RateLimited):
        accounts.create("::ffff:198.51.100.1")


def test_no_client_is_not_counted(accounts: PgAccounts, database: Database):
    for _ in range(ACCOUNTS_PER_CLIENT + 2):
        accounts.create()
    assert rows(database) == 0


def test_every_join_is_a_guess_right_code_or_wrong_and_the_limit_stops_a_right_one(accounts: PgAccounts):
    host = accounts.create().account_id
    for _ in range(GUESSES_PER_CLIENT - 1):
        with pytest.raises(BadCode):
            accounts.join(None, "AAAA-BBBB", A)
    with pytest.raises(BadCode):
        accounts.join(None, "not a code", A)
    code = accounts.code(host).code
    with pytest.raises(RateLimited) as refused:
        accounts.join(None, code, A)
    assert (refused.value.scope, refused.value.retry_after_s) == ("code_guess", GUESS_WINDOW_S)
    assert accounts.join(None, code, B).account_id == host


def test_the_two_limits_do_not_share_a_count(accounts: PgAccounts):
    fill(accounts, A)
    with pytest.raises(BadCode):
        accounts.join(None, "AAAA-BBBB", A)


def test_rows_past_the_window_go_when_the_kind_is_written_and_rows_inside_it_stay(
        accounts: PgAccounts, database: Database, impl_clock: Stepped):
    for _ in range(3):
        accounts.create(A)
    with pytest.raises(BadCode):
        accounts.join(None, "AAAA-BBBB", A)
    impl_clock.advance(ACCOUNT_WINDOW_S - 1)
    accounts.create(B)
    assert rows(database, "new_account") == 4
    impl_clock.advance(1)
    accounts.create(B)
    assert rows(database, "new_account") == 2
    assert rows(database, "code_guess") == 1   # a kind is trimmed by its own writer only


def test_what_is_stored_and_logged_is_never_the_address(accounts: PgAccounts, database: Database,
                                                        caplog: pytest.LogCaptureFixture):
    caplog.set_level(logging.INFO)
    fill(accounts, A)
    with pytest.raises(RateLimited):
        accounts.create(A)
    with database.engine.connect() as conn:
        who = [bytes(w) for w in conn.execute(text("SELECT who FROM tries")).scalars()]
    assert len(set(who)) == 1 and len(who[0]) == 32 and A.encode() not in who[0]
    refused = [r for r in caplog.records if r.msg == "limit.refused"]
    assert [r.fields for r in refused] == [  # type: ignore[attr-defined] -- the logs module's fields attribute
        {"kind": "new_account", "scope": "client", "who": logs.tag(who[0].hex()), "count": ACCOUNTS_PER_CLIENT,
         "limit": ACCOUNTS_PER_CLIENT, "window_s": ACCOUNT_WINDOW_S, "retry_after_s": ACCOUNT_WINDOW_S}]
    assert A not in caplog.text
