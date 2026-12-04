"""Achievements on Postgres (`accounts/achievements.py`): kept once with the time first earned, unseen until the shelf
shows them, outliving the save that earned them, carried by a join, and sparing their account from the prune."""
from gotobeds_app import engine
import logging
from collections.abc import Generator
from contextlib import nullcontext

import pytest
from sqlalchemy import text

from gotobeds_app.accounts.achievements import PgAchievements
from gotobeds_app.accounts.interface import PRUNE_AFTER_S
from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.api.views import achievements as view
from gotobeds_app.db import unit
from gotobeds_app.db.engine import Database, connect
from gotobeds_app.engine import State, World, new_game
from gotobeds_app.saves.interface import Command
from gotobeds_app.saves.service import PgSaves
from gotobeds_app.services import Services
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
    assert set(now) == {"a", "b", "c"} and (now["a"], now["b"]) == (first["a"], first["b"])
    assert now["c"].earned_at > first["a"].earned_at
    assert jars.record(one, []) == [] and jars.earned(other) == {}


def test_deleting_the_save_that_earned_a_jar_keeps_the_jar(database: Database, impl_clock: Stepped):
    accounts, saves = PgAccounts(database.engine, impl_clock), PgSaves(database.engine, impl_clock, 1, format=engine.FORMAT)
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
    assert set(after) == {"a", "b"} and after["b"] == earned["b"] and after["a"].earned_at < earned["a"].earned_at


def test_an_old_account_holding_only_a_jar_is_not_pruned(database: Database, impl_clock: Stepped):
    accounts, jars = PgAccounts(database.engine, impl_clock), PgAchievements(database.engine, impl_clock)
    kept, empty = accounts.create().account_id, accounts.create().account_id
    jars.record(kept, ["a"])
    impl_clock.advance(PRUNE_AFTER_S + 10)
    accounts.create()
    with database.engine.connect() as conn:
        left = {int(i) for i in conn.execute(text("SELECT id FROM accounts")).scalars()}
    assert kept in left and empty not in left


@pytest.mark.parametrize("in_unit", [False, True])
def test_a_join_between_the_append_and_keeping_the_jars_is_logged_not_raised(
        database: Database, impl_clock: Stepped, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture,
        in_unit: bool):
    """In a request's unit the jars' insert is autocommitted (`unit.write_one`); outside one it has its own transaction."""
    accounts, saves = PgAccounts(database.engine, impl_clock), PgSaves(database.engine, impl_clock, 1, format=engine.FORMAT)
    here, there = accounts.create(), accounts.create()
    save = saves.create(here.account_id).save_id
    saves.append(here.account_id, save, 0, [Command("x", {})])
    accounts.join(here.token, accounts.code(there.account_id).code)

    def one_jar(state: State, world: World) -> tuple[str, ...]:
        return ("a",)
    monkeypatch.setattr(view.engine, "earned", one_jar)
    caplog.set_level(logging.WARNING)
    svc = Services(achievements=PgAchievements(database.engine, impl_clock))
    with unit.scope() if in_unit else nullcontext():
        view.keep_earned(svc, here.account_id, new_game(0, svc.world))
    with database.engine.connect() as conn:
        rows = conn.execute(text("SELECT count(*) FROM achievements WHERE account_id = :a"), {"a": here.account_id})
        assert rows.scalar() == 0
    lines = [getattr(r, "fields") for r in caplog.records if r.msg == "achievements.not_kept"]
    assert lines == [{"account": here.account_id, "reason": "account_gone"}]


def test_a_jar_is_unseen_until_the_shelf_marks_it_and_a_later_one_stays_unseen(database: Database, impl_clock: Stepped):
    accounts, jars = PgAccounts(database.engine, impl_clock), PgAchievements(database.engine, impl_clock)
    one, other = accounts.create().account_id, accounts.create().account_id
    jars.record(one, ["a", "b"])
    jars.record(other, ["a"])
    assert {i: h.seen for i, h in jars.earned(one).items()} == {"a": False, "b": False}
    jars.see(one, ["a", "nope"])
    jars.record(one, ["a", "c"])
    assert {i: h.seen for i, h in jars.earned(one).items()} == {"a": True, "b": False, "c": False}
    assert not jars.earned(other)["a"].seen
    host = accounts.create()
    jars.record(host.account_id, ["c"])
    guest = accounts.create()
    jars.record(guest.account_id, ["a", "c"])
    jars.see(guest.account_id, ["a"])
    accounts.join(guest.token, accounts.code(host.account_id).code)
    assert {i: h.seen for i, h in jars.earned(host.account_id).items()} == {"a": True, "c": False}
