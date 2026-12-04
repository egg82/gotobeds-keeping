"""A daily limit on a real database (accounts/limits.py, `take_daily`): one row per client and UTC day, a refused try
taken back with its transaction, the count starting again at midnight UTC, and old days trimmed by a day's first try."""
from collections.abc import Generator
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from gotobeds_app.accounts import limits
from gotobeds_app.accounts.interface import RateLimited
from gotobeds_app.db.engine import Database, connect

LIMIT = limits.Daily("command", 3)
A, B = b"a" * 32, b"b" * 32
NOON = datetime(2030, 3, 4, 12, 0, tzinfo=timezone.utc)


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = connect(impl_url)
    yield db
    db.close()


def take(database: Database, who: bytes, at: datetime) -> None:
    with database.engine.begin() as conn:
        limits.take_daily(conn, LIMIT, who, at)


def counts(database: Database) -> list[tuple[bytes, date, int]]:
    with database.engine.connect() as conn:
        return [(bytes(r[0]), r[1], r[2]) for r in conn.execute(text("SELECT who, day, n FROM daily_tries ORDER BY day, who"))]


def test_a_day_of_tries_is_one_row_and_the_one_past_the_limit_is_refused_until_midnight(database: Database):
    for minute in range(LIMIT.n):
        take(database, A, NOON + timedelta(minutes=minute))
    with pytest.raises(RateLimited) as refused:
        take(database, A, NOON)
    assert (refused.value.scope, refused.value.retry_after_s) == ("command", 12 * 3600)
    assert counts(database) == [(A, NOON.date(), LIMIT.n)]


def test_a_refused_try_is_taken_back_with_its_transaction(database: Database):
    for _ in range(LIMIT.n):
        take(database, A, NOON)
    for _ in range(4):
        with pytest.raises(RateLimited):
            take(database, A, NOON)
    assert counts(database) == [(A, NOON.date(), LIMIT.n)]


def test_clients_do_not_share_a_count_and_the_day_is_utc(database: Database):
    for _ in range(LIMIT.n):
        take(database, A, NOON)
    take(database, B, NOON)
    late = datetime(2030, 3, 4, 23, 30, tzinfo=timezone(timedelta(hours=-5)))  # 04:30 UTC on the 5th
    take(database, A, late)
    assert counts(database) == [(A, NOON.date(), LIMIT.n), (B, NOON.date(), 1), (A, date(2030, 3, 5), 1)]


def test_a_clients_first_try_of_a_day_trims_the_days_before_yesterday_and_keeps_yesterday(database: Database):
    take(database, A, NOON - timedelta(days=2))
    take(database, B, NOON - timedelta(days=1))
    take(database, A, NOON - timedelta(days=1))
    assert len(counts(database)) == 3
    take(database, B, NOON)
    assert counts(database) == [(A, NOON.date() - timedelta(days=1), 1), (B, NOON.date() - timedelta(days=1), 1),
                                (B, NOON.date(), 1)]


def test_a_second_try_of_the_day_does_not_trim(database: Database):
    take(database, A, NOON)
    with database.engine.begin() as conn:
        conn.execute(text("INSERT INTO daily_tries (kind, who, day, n) VALUES ('command', :b, :d, 1)"),
                     {"b": B, "d": NOON.date() - timedelta(days=5)})
    take(database, A, NOON)
    assert (B, NOON.date() - timedelta(days=5), 1) in counts(database)
