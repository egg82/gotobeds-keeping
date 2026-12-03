"""Two requests on two saves of one account never deadlock, however their locks cross. Each append is held just after
it takes its own save's row, until the other request has gone as far as it can, so the crossing is forced rather than
raced. The saves are first put in the state a build older than save numbers left (no number) where the schema allows it."""
import threading
import time
from collections.abc import Callable, Generator

import psycopg
import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError, IntegrityError

from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db import saves as rows
from gotobeds_app.db.engine import Database, connect
from gotobeds_app.saves.interface import Command
from gotobeds_app.saves.service import PgSaves
from tests.db.impl_fixture import Stepped


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = connect(impl_url, max_size=6)
    yield db
    db.close()


def _two_saves(database: Database, clock: Stepped) -> tuple[PgSaves, int, int, int]:
    saves = PgSaves(database.engine, clock, 1, "a")
    account = PgAccounts(database.engine, clock).create().account_id
    first, second = saves.create(account).save_id, saves.create(account).save_id
    try:
        with database.engine.begin() as conn:
            conn.execute(text("UPDATE saves SET number = NULL WHERE account_id = :a"), {"a": account})
    except IntegrityError as ex:
        assert isinstance(ex.orig, psycopg.errors.NotNullViolation)
    return saves, account, first, second


def _hold_after_lock(monkeypatch: pytest.MonkeyPatch, wait: Callable[[], object]) -> None:
    """Each thread's first `rows.lock` takes the row, then calls `wait` before going on."""
    real, held = rows.lock, set[int]()

    def gated(conn: Connection, account_id: int, save_id: int) -> rows.SaveRecord | None:
        found = real(conn, account_id, save_id)
        if threading.get_ident() not in held:
            held.add(threading.get_ident())
            wait()
        return found

    monkeypatch.setattr(rows, "lock", gated)


class Requests:
    """Calls run on their own threads; `settle` joins them and raises the first one's database error, unwrapped."""

    def __init__(self) -> None:
        self.threads: list[threading.Thread] = []
        self.errors: list[BaseException] = []

    def start(self, call: Callable[[], object]) -> threading.Thread:
        def run() -> None:
            try:
                call()
            except BaseException as ex:
                self.errors.append(ex)

        thread = threading.Thread(target=run, daemon=True)
        self.threads.append(thread)
        thread.start()
        return thread

    def settle(self) -> None:
        for t in self.threads:
            t.join(10)
        assert not any(t.is_alive() for t in self.threads)
        for ex in self.errors:
            raise ex.orig if isinstance(ex, DBAPIError) and isinstance(ex.orig, Exception) else ex


def _blocked_or_done(url: str, thread: threading.Thread) -> None:
    with psycopg.connect(url, autocommit=True) as conn:
        for _ in range(2000):
            if not thread.is_alive():
                return
            waiting = conn.execute("SELECT count(*) FROM pg_stat_activity WHERE wait_event_type = 'Lock' "
                                   "AND datname = current_database()").fetchone()
            if waiting is not None and waiting[0] > 0:
                return
            time.sleep(0.005)
    raise AssertionError("the list neither finished nor came to wait on a lock")


@pytest.mark.xfail(strict=True, raises=psycopg.errors.DeadlockDetected, reason="append numbers saves after its save's row")
def test_two_appends_on_two_saves_of_one_account_both_commit(database: Database, impl_clock: Stepped,
                                                            monkeypatch: pytest.MonkeyPatch):
    saves, account, first, second = _two_saves(database, impl_clock)
    both = threading.Barrier(2, timeout=10)
    _hold_after_lock(monkeypatch, both.wait)
    requests = Requests()
    for save_id in (first, second):
        requests.start(lambda s=save_id: saves.append(account, s, 0, [Command("x", {})]))
    requests.settle()
    assert [i.commands for i in saves.list(account)] == [1, 1]


@pytest.mark.xfail(strict=True, raises=psycopg.errors.DeadlockDetected, reason="append numbers saves after its save's row")
def test_an_append_crossed_with_a_list_both_finish(database: Database, impl_url: str, impl_clock: Stepped,
                                                  monkeypatch: pytest.MonkeyPatch):
    saves, account, first, _ = _two_saves(database, impl_clock)
    holding, go = threading.Event(), threading.Event()
    _hold_after_lock(monkeypatch, lambda: (holding.set(), go.wait(10)))
    requests = Requests()
    requests.start(lambda: saves.append(account, first, 0, [Command("x", {})]))
    assert holding.wait(10)
    _blocked_or_done(impl_url, requests.start(lambda: saves.list(account)))
    go.set()
    requests.settle()
    assert [i.commands for i in saves.list(account)] == [1, 0]
