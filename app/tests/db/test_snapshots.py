"""A save's snapshot on a real database: written with the commands it follows, read back with the log in one load,
only by the rules that made it, and only ever moved forward."""
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import event, text

from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db.engine import Database, connect
from gotobeds_app.saves.interface import Command, Snapshot, Stored
from gotobeds_app.saves.service import PgSaves
from gotobeds_app.saves.rules import digest_of, rules_digest
from tests.db.impl_fixture import Stepped


@pytest.fixture
def database(impl_url: str) -> Generator[Database]:
    db = connect(impl_url)
    yield db
    db.close()


def _save(database: Database, impl_clock: Stepped) -> tuple[int, int]:
    account = PgAccounts(database.engine, impl_clock).create().account_id
    return account, PgSaves(database.engine, impl_clock, 1, "a").create(account).save_id


def test_a_snapshot_is_written_with_its_commands_and_read_back_at_the_log_length(database: Database, impl_clock: Stepped):
    saves = PgSaves(database.engine, impl_clock, 1, "a")
    account, save_id = _save(database, impl_clock)
    assert saves.load(account, save_id).snapshot is None
    saves.append(account, save_id, 0, [Command("x", {}), Command("y", {})], snapshot={"turn": 2, "ids": ["p", "q"]})
    stored = saves.load(account, save_id)
    assert stored.snapshot == Snapshot(2, {"turn": 2, "ids": ["p", "q"]}) and len(stored.tail) == 0 and stored.info.commands == 2
    saves.append(account, save_id, 2, [Command("z", {})])
    stored = saves.load(account, save_id)
    assert stored.snapshot == Snapshot(2, {"turn": 2, "ids": ["p", "q"]}) and len(stored.tail) == 1 and stored.info.commands == 3
    whole = saves.load(account, save_id, whole=True)
    assert whole.snapshot is None and [c.kind for c in whole.tail] == ["x", "y", "z"]


def test_only_the_rules_that_made_a_snapshot_read_it_and_other_rules_replace_it(database: Database, impl_clock: Stepped):
    a, b = PgSaves(database.engine, impl_clock, 1, "a"), PgSaves(database.engine, impl_clock, 1, "b")
    account, save_id = _save(database, impl_clock)
    a.append(account, save_id, 0, [Command("x", {})], snapshot={"by": "a"})
    assert b.load(account, save_id).snapshot is None
    b.append(account, save_id, 1, [Command("y", {})], snapshot={"by": "b"})
    assert (a.load(account, save_id).snapshot, b.load(account, save_id).snapshot) == (None, Snapshot(2, {"by": "b"}))


def test_a_snapshot_never_moves_back_and_one_past_the_log_is_not_served(database: Database, impl_clock: Stepped):
    saves = PgSaves(database.engine, impl_clock, 1, "a")
    account, save_id = _save(database, impl_clock)
    saves.append(account, save_id, 0, [Command("x", {})], snapshot={"at": 1})
    with database.engine.begin() as conn:
        conn.execute(text("UPDATE save_snapshots SET position = 5"))
    saves.append(account, save_id, 1, [Command("y", {})], snapshot={"at": 2})
    with database.engine.connect() as conn:
        assert conn.execute(text("SELECT position, state->>'at' FROM save_snapshots")).one() == (5, "1")
    stored = saves.load(account, save_id)
    assert stored.snapshot is None and [c.kind for c in stored.tail] == ["x", "y"]


def _rows_read(database: Database, load: Callable[[], Stored]) -> tuple[Stored, list[int]]:
    """What `load` returned, and how many rows each statement it sent that names the command log fetched."""
    read: list[int] = []

    def count(conn: object, cursor: Any, statement: str, *_: object) -> None:
        if "save_commands" in statement:
            read.append(cursor.rowcount)

    event.listen(database.engine, "after_cursor_execute", count)
    try:
        return load(), read
    finally:
        event.remove(database.engine, "after_cursor_execute", count)


def test_a_load_with_a_current_snapshot_reads_only_the_commands_after_it(database: Database, impl_clock: Stepped):
    saves = PgSaves(database.engine, impl_clock, 1, "a")
    account, save_id = _save(database, impl_clock)
    saves.append(account, save_id, 0, [Command("x", {"i": i}) for i in range(40)], snapshot={"at": 40})
    saves.append(account, save_id, 40, [Command("y", {}), Command("z", {})])
    stored, read = _rows_read(database, lambda: saves.load(account, save_id))
    assert stored.snapshot == Snapshot(40, {"at": 40}) and stored.info.commands == 42
    assert read == [2]


def test_deleting_a_save_removes_its_snapshot(database: Database, impl_clock: Stepped):
    saves = PgSaves(database.engine, impl_clock, 1, "a")
    account, save_id = _save(database, impl_clock)
    saves.append(account, save_id, 0, [Command("x", {})], snapshot={"at": 1})
    saves.delete(account, save_id)
    with database.engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM save_snapshots")).scalar_one() == 0


def test_by_default_snapshots_are_made_and_read_under_this_builds_digest(database: Database, impl_clock: Stepped):
    account, save_id = _save(database, impl_clock)
    PgSaves(database.engine, impl_clock, 1).append(account, save_id, 0, [Command("x", {})], snapshot={"at": 1})
    assert PgSaves(database.engine, impl_clock, 1, rules_digest()).load(account, save_id).snapshot == Snapshot(1, {"at": 1})


def test_the_digest_moves_with_any_source_or_data_and_not_with_the_page_bundle(tmp_path: Path):
    (tmp_path / "engine").mkdir()
    (tmp_path / "build").mkdir()
    (tmp_path / "engine" / "play.py").write_text("x = 1\n")
    (tmp_path / "data.json").write_text("{}")
    first = digest_of(tmp_path)
    (tmp_path / "build" / "bundle.json").write_text("[]")
    assert digest_of(tmp_path) == first
    (tmp_path / "data.json").write_text('{"a": 1}')
    second = digest_of(tmp_path)
    (tmp_path / "engine" / "play.py").write_text("x = 2\n")
    assert len({first, second, digest_of(tmp_path)}) == 3
