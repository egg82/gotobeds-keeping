"""Achievements on Postgres (`accounts/achievements.py`): kept once with the time first earned, outliving the save that
earned them, carried by a join, and sparing their account from the prune."""
from collections.abc import Generator

import pytest
from sqlalchemy import text

from gotobeds_app.accounts.achievements import PgAchievements
from gotobeds_app.accounts.interface import PRUNE_AFTER_S
from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db.engine import Database, connect
from gotobeds_app.saves.service import PgSaves
from tests.db.impl_fixture import Stepped


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = connect(impl_url)
    yield db
    db.close()


def test_a_jar_is_kept_once_with_the_time_it_was_first_earned(database: Database, impl_clock: Stepped):
    accounts, jars = PgAccounts(database.engine, impl_clock), PgAchievements(database.engine, impl_clock)
    one, other = accounts.create().account_id, accounts.create().account_id
    assert jars.record(one, ["a", "b"]) == ["a", "b"]
    first = jars.earned(one)
    impl_clock.advance(60)
    assert jars.record(one, ["c", "a", "b"]) == ["c"]
    now = jars.earned(one)
    assert set(now) == {"a", "b", "c"} and (now["a"], now["b"]) == (first["a"], first["b"]) and now["c"] > first["a"]
    assert jars.record(one, []) == [] and jars.earned(other) == {}


def test_deleting_the_save_that_earned_a_jar_keeps_the_jar(database: Database, impl_clock: Stepped):
    accounts, saves = PgAccounts(database.engine, impl_clock), PgSaves(database.engine, impl_clock, 1)
    jars = PgAchievements(database.engine, impl_clock)
    account = accounts.create().account_id
    save = saves.create(account).save_id
    jars.record(account, ["a"])
    saves.delete(account, save)
    assert set(jars.earned(account)) == {"a"}


def test_a_join_gives_the_codes_account_every_jar_the_joining_one_held(database: Database, impl_clock: Stepped):
    accounts, jars = PgAccounts(database.engine, impl_clock), PgAchievements(database.engine, impl_clock)
    host, guest = accounts.create(), accounts.create()
    jars.record(host.account_id, ["a"])
    impl_clock.advance(60)
    jars.record(guest.account_id, ["a", "b"])
    earned = jars.earned(guest.account_id)
    accounts.join(guest.token, accounts.code(host.account_id).code)
    after = jars.earned(host.account_id)
    assert set(after) == {"a", "b"} and after["b"] == earned["b"] and after["a"] < earned["a"]


def test_an_old_account_holding_only_a_jar_is_not_pruned(database: Database, impl_clock: Stepped):
    accounts, jars = PgAccounts(database.engine, impl_clock), PgAchievements(database.engine, impl_clock)
    kept, empty = accounts.create().account_id, accounts.create().account_id
    jars.record(kept, ["a"])
    impl_clock.advance(PRUNE_AFTER_S + 10)
    accounts.create()
    with database.engine.connect() as conn:
        left = {int(i) for i in conn.execute(text("SELECT id FROM accounts")).scalars()}
    assert kept in left and empty not in left
