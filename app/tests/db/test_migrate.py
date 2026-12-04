"""`migrate` against a real Postgres: idempotent, safe for two pods at once, and untouched when ahead."""
import shutil
import threading
from pathlib import Path

import psycopg
import pytest
from tests import pg
from gotobeds_app.db import migrate as migrate_module
from gotobeds_app.db.migrate import migrate


def _tables(url: str) -> set[str]:
    with psycopg.connect(url) as conn:
        rows = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'").fetchall()
    return {r[0] for r in rows}


def test_migrate_builds_the_schema_and_runs_again_harmlessly(impl_url: str):
    migrate(impl_url)
    migrate(impl_url)
    assert {"accounts", "sessions", "transfer_codes", "saves", "save_commands", "tries", "achievements", "alembic_version"} <= _tables(impl_url)


def test_two_pods_migrating_at_once_take_turns(impl_url: str):
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS daily_tries, save_places; DROP TABLE achievements, tries, save_snapshots, save_commands, saves, transfer_codes, sessions, accounts, alembic_version")
    errors: list[BaseException] = []

    def run() -> None:
        try:
            migrate(impl_url)
        except BaseException as ex:
            errors.append(ex)

    threads = [threading.Thread(target=run) for _ in range(2)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == [] and "saves" in _tables(impl_url)


def test_the_lock_is_held_while_a_migrate_runs(impl_url: str):
    with psycopg.connect(impl_url) as holder:
        holder.execute("SELECT pg_advisory_xact_lock(%s)", (migrate_module.MIGRATE_LOCK,))
        done = threading.Event()
        threading.Thread(target=lambda: (migrate(impl_url), done.set()), daemon=True).start()
        pg.wait_until_blocked(impl_url)
        assert not done.is_set()
        holder.rollback()
        assert done.wait(3)


def test_a_database_ahead_of_this_build_is_left_alone(impl_url: str):
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("UPDATE alembic_version SET version_num = '9999'")
    migrate(impl_url)
    with psycopg.connect(impl_url) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone() == ("9999",)



def test_the_save_numbers_migration_numbers_existing_saves_in_creation_order_and_sets_each_counter(impl_url: str, tmp_path: Path):
    before = tmp_path / "alembic"
    shutil.copytree(migrate_module.SCRIPTS, before, ignore=shutil.ignore_patterns("__pycache__"))
    for later in before.glob("versions/*.py"):
        if later.name >= "0003":   # 0003 and every revision built on it
            later.unlink()
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS daily_tries, save_places; DROP TABLE achievements, tries, save_snapshots, save_commands, saves, transfer_codes, sessions, accounts, alembic_version")
    migrate(impl_url, scripts=before)
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("INSERT INTO accounts (created_at) VALUES (now()), (now()), (now())")
        ids = [r[0] for r in conn.execute("SELECT id FROM accounts ORDER BY id").fetchall()]
        for account, at in ((ids[0], 3), (ids[0], 1), (ids[0], 2), (ids[1], 1)):
            conn.execute("INSERT INTO saves (account_id, seed, created_at, updated_at, commands, release) "
                         "VALUES (%s, 1, make_timestamptz(2030, 1, %s, 0, 0, 0), now(), 0, 1)", (account, at))
    migrate(impl_url)
    with psycopg.connect(impl_url) as conn:
        numbered = conn.execute("SELECT account_id, extract(day from created_at)::int, number FROM saves "
                                "ORDER BY account_id, number").fetchall()
        counters = conn.execute("SELECT id, next_save_number FROM accounts ORDER BY id").fetchall()
    assert numbered == [(ids[0], 1, 1), (ids[0], 2, 2), (ids[0], 3, 3), (ids[1], 1, 1)]
    assert counters == [(ids[0], 4), (ids[1], 2), (ids[2], 1)]


def test_saves_left_without_a_number_are_numbered_as_the_app_numbered_them_and_then_a_number_is_required(
        impl_url: str, tmp_path: Path):
    before = tmp_path / "alembic"
    shutil.copytree(migrate_module.SCRIPTS, before, ignore=shutil.ignore_patterns("__pycache__"))
    for later in before.glob("versions/*.py"):
        if later.name >= "0009":
            later.unlink()
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("DROP TABLE IF EXISTS save_places; DROP TABLE daily_tries, achievements, tries, save_snapshots, save_commands, saves, transfer_codes, sessions, accounts, alembic_version")
    migrate(impl_url, scripts=before)
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("INSERT INTO accounts (created_at, next_save_number) VALUES (now(), 5), (now(), 1), (now(), 4)")
        a, b, c = (int(r[0]) for r in conn.execute("SELECT id FROM accounts ORDER BY id").fetchall())   # a gave out 3, 4
        for account, day, number in ((a, 2, 1), (a, 4, None), (a, 1, None), (a, 3, 2), (b, 2, None), (b, 1, None),
                                     (b, 1, None), (c, 1, 3)):
            conn.execute("INSERT INTO saves (account_id, seed, created_at, updated_at, commands, release, number) "
                         "VALUES (%s, %s, make_timestamptz(2030, 1, %s, 0, 0, 0), now(), 0, 1, %s)",
                         (account, day * 10 + (number or 0), day, number))
    migrate(impl_url)
    with psycopg.connect(impl_url) as conn:
        numbered = conn.execute("SELECT account_id, seed, number FROM saves ORDER BY id").fetchall()
        counters = conn.execute("SELECT id, next_save_number FROM accounts ORDER BY id").fetchall()
    assert numbered == [(a, 21, 1), (a, 40, 6), (a, 10, 5), (a, 32, 2), (b, 20, 3), (b, 10, 1), (b, 10, 2), (c, 13, 3)]
    assert counters == [(a, 7), (b, 4), (c, 4)]
    with psycopg.connect(impl_url) as conn, pytest.raises(psycopg.errors.NotNullViolation):
        conn.execute("INSERT INTO saves (account_id, seed, created_at, updated_at, commands, release) "
                     "VALUES (%s, 1, now(), now(), 0, 1)", (a,))   # what a build older than 0003 writes
