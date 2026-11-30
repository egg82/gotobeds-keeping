"""`migrate` against a real Postgres: idempotent, safe for two pods at once, and untouched when ahead."""
import threading

import psycopg
from gotobeds_app.db import migrate as migrate_module
from gotobeds_app.db.migrate import migrate


def _tables(url: str) -> set[str]:
    with psycopg.connect(url) as conn:
        rows = conn.execute("SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'").fetchall()
    return {r[0] for r in rows}


def test_migrate_builds_the_schema_and_runs_again_harmlessly(impl_url: str):
    migrate(impl_url)
    migrate(impl_url)
    assert {"accounts", "sessions", "transfer_codes", "saves", "save_commands", "tries", "alembic_version"} <= _tables(impl_url)


def test_two_pods_migrating_at_once_take_turns(impl_url: str):
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("DROP TABLE tries, save_commands, saves, transfer_codes, sessions, accounts, alembic_version")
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
        assert not done.wait(0.5)
        holder.rollback()
        assert done.wait(3)


def test_a_database_ahead_of_this_build_is_left_alone(impl_url: str):
    with psycopg.connect(impl_url, autocommit=True) as conn:
        conn.execute("UPDATE alembic_version SET version_num = '9999'")
    migrate(impl_url)
    with psycopg.connect(impl_url) as conn:
        assert conn.execute("SELECT version_num FROM alembic_version").fetchone() == ("9999",)

