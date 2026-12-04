"""Where a load starts, on a real database: the checkpoint a command writes with its commands, read by every build
whatever its rules and only ever moved forward, or the snapshot a read left under this build's rules when it is at least
as far; read back with the log in one load. `keep` never touches the checkpoint."""
from gotobeds_app import engine
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import event, text

from gotobeds_app.accounts.service import PgAccounts
from gotobeds_app.db.checkpoints import CheckpointRecord, written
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
    return account, PgSaves(database.engine, impl_clock, 1, "a", format=engine.FORMAT).create(account).save_id


def _checkpoint(database: Database) -> tuple[Any, ...] | None:
    with database.engine.connect() as conn:
        found = conn.execute(text("SELECT position, format, rules, release, state->>'by' FROM save_checkpoints")).one_or_none()
    return None if found is None else tuple(found)


def test_a_checkpoint_is_written_with_its_commands_and_read_back_at_the_log_length(database: Database, impl_clock: Stepped):
    saves = PgSaves(database.engine, impl_clock, 1, "a", format=7)
    account, save_id = _save(database, impl_clock)
    assert saves.load(account, save_id).snapshot is None
    saves.append(account, save_id, 0, [Command("x", {}), Command("y", {})], snapshot={"turn": 2, "ids": ["p", "q"]})
    stored = saves.load(account, save_id)
    assert stored.snapshot == Snapshot(2, {"turn": 2, "ids": ["p", "q"]}, 7) and stored.tail == () and stored.info.commands == 2
    saves.append(account, save_id, 2, [Command("z", {})])
    stored = saves.load(account, save_id)
    assert stored.snapshot == Snapshot(2, {"turn": 2, "ids": ["p", "q"]}, 7) and len(stored.tail) == 1
    whole = saves.load(account, save_id, whole=True)
    assert whole.snapshot is None and [c.kind for c in whole.tail] == ["x", "y", "z"]


def test_every_build_reads_the_checkpoint_and_its_own_snapshot_wins_only_when_as_far(database: Database, impl_clock: Stepped):
    a, b = PgSaves(database.engine, impl_clock, 1, "a", format=engine.FORMAT), PgSaves(database.engine, impl_clock, 1, "b", format=engine.FORMAT)
    account, save_id = _save(database, impl_clock)
    a.append(account, save_id, 0, [Command("x", {})], snapshot={"by": "a"})
    assert b.load(account, save_id).snapshot == Snapshot(1, {"by": "a"}, engine.FORMAT)
    b.keep(account, save_id, Snapshot(1, {"by": "b read"}))
    assert (a.load(account, save_id).snapshot, b.load(account, save_id).snapshot) == (
        Snapshot(1, {"by": "a"}, engine.FORMAT), Snapshot(1, {"by": "b read"}))
    a.append(account, save_id, 1, [Command("y", {})], snapshot={"by": "a again"})
    assert b.load(account, save_id).snapshot == Snapshot(2, {"by": "a again"}, engine.FORMAT)


def test_keeping_a_snapshot_never_touches_the_checkpoint(database: Database, impl_clock: Stepped):
    account, save_id = _save(database, impl_clock)
    PgSaves(database.engine, impl_clock, 1, "a", format=engine.FORMAT).append(account, save_id, 0, [Command("x", {})], snapshot={"by": "a"})
    PgSaves(database.engine, impl_clock, 1, "b", format=engine.FORMAT).keep(account, save_id, Snapshot(1, {"by": "b"}))
    assert _checkpoint(database) == (1, engine.FORMAT, "a", 1, "a")


@pytest.mark.parametrize("position,fmt,moves", [(1, 3, False), (2, 2, False), (2, 3, False), (2, 4, True), (3, 3, True),
                                                (3, 2, False)])
def test_a_checkpoint_moves_only_forward_never_to_a_lower_position_or_an_older_format(
        database: Database, impl_clock: Stepped, position: int, fmt: int, moves: bool):
    """Held at position 2, format 3. The last two rows are the controls of the axes: a later position moves it, and does
    not when its format is older."""
    account, save_id = _save(database, impl_clock)
    PgSaves(database.engine, impl_clock, 1, "a", format=3).append(account, save_id, 0, [Command("x", {})] * 3,
                                                                   snapshot={"by": "held"})
    with database.engine.begin() as conn:
        conn.execute(text("UPDATE save_checkpoints SET position = 2"))
        conn.execute(written(save_id, position, 1, CheckpointRecord(fmt, "b", {"by": "new"})))
    assert _checkpoint(database) == ((position, fmt, "b", 1, "new") if moves else (2, 3, "a", 1, "held"))


def test_a_checkpoint_past_the_log_is_not_served(database: Database, impl_clock: Stepped):
    saves = PgSaves(database.engine, impl_clock, 1, "a", format=engine.FORMAT)
    account, save_id = _save(database, impl_clock)
    saves.append(account, save_id, 0, [Command("x", {})], snapshot={"at": 1})
    with database.engine.begin() as conn:
        conn.execute(text("UPDATE save_checkpoints SET position = 5"))
    stored = saves.load(account, save_id)
    assert stored.snapshot is None and [c.kind for c in stored.tail] == ["x"]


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


@pytest.mark.parametrize("start", ["checkpoint", "snapshot"])
def test_a_load_reads_only_the_commands_after_its_start(database: Database, impl_clock: Stepped, start: str):
    saves = PgSaves(database.engine, impl_clock, 1, "a", format=engine.FORMAT)
    account, save_id = _save(database, impl_clock)
    saves.append(account, save_id, 0, [Command("x", {"i": i}) for i in range(40)], snapshot={"at": 40})
    saves.append(account, save_id, 40, [Command("y", {}), Command("z", {})] * 20)
    if start == "snapshot":
        saves.keep(account, save_id, Snapshot(78, {"at": 78}))
    stored, read = _rows_read(database, lambda: saves.load(account, save_id))
    assert stored.info.commands == 80 and stored.snapshot is not None
    assert read == [80 - stored.snapshot.position] and stored.snapshot.position == (40 if start == "checkpoint" else 78)


def test_deleting_a_save_removes_its_checkpoint_and_snapshot(database: Database, impl_clock: Stepped):
    saves = PgSaves(database.engine, impl_clock, 1, "a", format=engine.FORMAT)
    account, save_id = _save(database, impl_clock)
    saves.append(account, save_id, 0, [Command("x", {})], snapshot={"at": 1})
    PgSaves(database.engine, impl_clock, 1, "b", format=engine.FORMAT).keep(account, save_id, Snapshot(1, {"at": 1}))
    saves.delete(account, save_id)
    with database.engine.connect() as conn:
        assert conn.execute(text("SELECT (SELECT count(*) FROM save_checkpoints) + (SELECT count(*) FROM save_snapshots)")).scalar_one() == 0


def test_by_default_a_checkpoint_carries_this_builds_digest_and_the_writers_release(database: Database, impl_clock: Stepped):
    account, save_id = _save(database, impl_clock)
    PgSaves(database.engine, impl_clock, 4, format=engine.FORMAT).append(account, save_id, 0, [Command("x", {})], snapshot={"by": "me"})
    assert _checkpoint(database) == (1, engine.FORMAT, rules_digest(), 4, "me")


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
