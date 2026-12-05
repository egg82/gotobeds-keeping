"""Checkpoint contract: where a store starts a save (saves/interface.py: `Snapshot`, `Stored.snapshot`, `Saves.append`,
`Saves.delete`; docs/decisions/days.md, "The game is deterministic; chance decides flavour only"). A command's write
leaves the save's checkpoint, at the store's format, and every later build reads it whatever its rules."""
import random
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select, update

from gotobeds_app import engine
from gotobeds_app.db.tables import save_checkpoints
from gotobeds_app.saves.interface import Snapshot, Stale, Unavailable
from tests.saves_contract.world import World
from tests.snapshot_contract.digest import other_rules
from tests.snapshot_contract.runs import WALKS, walk
from tests.snapshot_contract.store import check_served, commands, grow, wire

W = walk(*WALKS[0])
FORMAT = engine.FORMAT
"""The format the test stores write at (`tests/saves_contract/world.py`)."""


def fresh(world: World) -> tuple[int, int]:
    account = world.accounts.create().account_id
    return account, world.saves.create(account).save_id


def point(k: int) -> Snapshot:
    return Snapshot(k, wire(W, k), FORMAT)


def test_a_new_save_has_no_start(pg: World):
    account, save = fresh(pg)
    assert pg.saves.load(account, save).snapshot is None


def test_the_checkpoint_written_with_the_commands_is_served_at_the_logs_length_exactly_as_written(pg: World):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    assert pg.saves.load(account, save).snapshot == point(12)


def test_a_write_with_no_state_leaves_none_where_there_was_none(pg: World):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12, snapshot=False)
    stored = pg.saves.load(account, save)
    assert stored.snapshot is None and stored.info.commands == 12


def test_the_checkpoint_is_moved_forward_by_each_write_that_brings_one(pg: World):
    account, save = fresh(pg)
    at = grow(pg.saves, account, save, W, 0, 12)
    at = grow(pg.saves, account, save, W, at, 13)
    at = grow(pg.saves, account, save, W, at, 30)
    assert pg.saves.load(account, save).snapshot == point(30)


def test_a_write_with_no_state_leaves_the_checkpoint_behind_with_the_commands_after_it(pg: World):
    account, save = fresh(pg)
    at = grow(pg.saves, account, save, W, 0, 12)
    grow(pg.saves, account, save, W, at, 20, snapshot=False)
    stored = pg.saves.load(account, save)
    assert stored.info.commands == 20 and stored.snapshot == point(12)
    check_served(stored, W)


def test_a_refused_stale_write_leaves_the_log_and_the_checkpoint_as_they_were(pg: World):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    with pytest.raises(Stale):
        grow(pg.saves, account, save, W, 5, 30)
    stored = pg.saves.load(account, save)
    assert stored.info.commands == 12 and stored.snapshot == point(12)


def test_a_build_older_than_the_saves_writer_cannot_change_its_checkpoint(pg: World):
    account, save = fresh(pg)
    grow(pg.make_saves(5), account, save, W, 0, 12)
    with pytest.raises(Unavailable):
        grow(pg.make_saves(4), account, save, W, 12, 30)
    assert pg.make_saves(5).load(account, save).snapshot == point(12)


def test_a_newer_build_with_other_rules_starts_from_the_checkpoint_an_older_one_wrote(
        pg: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    account, save = fresh(pg)
    grow(pg.make_saves(5), account, save, W, 0, 12)
    with other_rules(tmp_path, monkeypatch, "other"):
        stored = pg.make_saves(6).load(account, save)
    assert stored.snapshot == point(12) and stored.tail == ()


def test_the_last_checkpoint_is_whoever_wrote_last_whatever_their_rules(
        pg: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    with other_rules(tmp_path, monkeypatch, "other"):
        other = pg.make_saves(1)
        grow(other, account, save, W, 12, 20, snapshot=False)
        assert other.load(account, save).snapshot == point(12)
        grow(other, account, save, W, 20, 25)
    back = pg.make_saves(1).load(account, save)
    assert back.snapshot == point(25)
    check_served(back, W)


def _set_checkpoint(world: World, **values: int) -> None:
    assert world.url is not None
    database = create_engine(world.url.replace("postgresql://", "postgresql+psycopg://"))
    try:
        with database.begin() as conn:
            conn.execute(update(save_checkpoints).values(**values))
    finally:
        database.dispose()


def test_a_checkpoint_that_somehow_stands_past_the_logs_end_is_not_served(pg: World):
    """Not reachable through `append`, whose checkpoint is always at the log's length it makes; the docstring still
    promises "at most the log's length", so a row that says otherwise is not served."""
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    _set_checkpoint(pg, position=13)
    stored = pg.saves.load(account, save)
    assert stored.info.commands == 12 and stored.snapshot is None


@pytest.mark.parametrize("fmt", [FORMAT + 1, FORMAT - 1])
def test_a_write_never_moves_the_checkpoint_back_a_format(pg: World, fmt: int):
    """A store writes at its own format: a checkpoint at a newer one (a build ahead of this store) stays as it is, and
    one at an older one is moved forward."""
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    _set_checkpoint(pg, format=fmt)
    grow(pg.saves, account, save, W, 12, 13)
    found = pg.saves.load(account, save).snapshot
    assert found is not None
    assert (found.position, found.format) == ((12, fmt) if fmt > FORMAT else (13, FORMAT))


def test_deleting_a_save_takes_its_checkpoint_and_only_its_checkpoint(pg: World):
    account, save = fresh(pg)
    other = pg.saves.create(account).save_id
    grow(pg.saves, account, save, W, 0, 12)
    grow(pg.saves, account, other, W, 0, 7)
    assert pg.url is not None
    database = create_engine(pg.url.replace("postgresql://", "postgresql+psycopg://"))
    try:
        with database.connect() as conn:
            assert conn.execute(select(func.count()).select_from(save_checkpoints)).scalar_one() == 2
            pg.saves.delete(account, save)
            assert conn.execute(select(func.count()).select_from(save_checkpoints)).scalar_one() == 1
            assert pg.saves.load(account, other).snapshot == point(7)
            pg.saves.delete(account, other)
            assert conn.execute(select(func.count()).select_from(save_checkpoints)).scalar_one() == 0
    finally:
        database.dispose()


@pytest.mark.parametrize("seed", range(6))
def test_whatever_the_sequence_of_writes_and_builds_the_start_served_is_the_last_written_and_the_log_gives_it(
        pg: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, seed: int):
    rng = random.Random(seed)
    w = walk(*WALKS[1])
    account, save = fresh(pg)
    at, last = 0, None
    for step in range(16):
        if at >= len(w.log) - 1:
            break
        end = min(at + rng.randint(1, 9), len(w.log) - 1)
        roll = rng.random()
        if roll < 0.15:
            with pytest.raises(Stale):
                pg.saves.append(account, save, at + 1, commands(w, at + 1, end + 1), wire(w, end + 1))
        elif roll < 0.35:
            with other_rules(tmp_path, monkeypatch, f"other{step}"):
                at = last = grow(pg.make_saves(1), account, save, w, at, end)
        else:
            at = grow(pg.saves, account, save, w, at, end, snapshot=roll < 0.85)
            last = at if roll < 0.85 else last
        stored = pg.saves.load(account, save)
        check_served(stored, w)
        assert stored.info.commands == at and (stored.snapshot is None) == (last is None)
        assert stored.snapshot is None or stored.snapshot.position == last
