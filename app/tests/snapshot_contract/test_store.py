"""Snapshot contract: what a store serves as a save's snapshot (saves/interface.py: `Snapshot`, `Stored.snapshot`,
`Saves.append`, `Saves.delete`; docs/decisions.md, "The game is deterministic; chance decides flavour only")."""
import random
from pathlib import Path

import pytest
from sqlalchemy import create_engine, func, select, update

from gotobeds_app.db.tables import save_snapshots
from gotobeds_app.saves.interface import Snapshot, Stale, Unavailable
from tests.saves_contract.world import World
from tests.snapshot_contract.digest import other_rules
from tests.snapshot_contract.runs import WALKS, walk
from tests.snapshot_contract.store import check_served, commands, grow, wire

W = walk(*WALKS[0])


def fresh(world: World) -> tuple[int, int]:
    account = world.accounts.create().account_id
    return account, world.saves.create(account).save_id


def test_a_new_save_has_no_snapshot(pg: World):
    account, save = fresh(pg)
    assert pg.saves.load(account, save).snapshot is None


def test_the_snapshot_written_with_the_commands_is_served_at_the_logs_length_exactly_as_written(pg: World):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    assert pg.saves.load(account, save).snapshot == Snapshot(12, wire(W, 12))


def test_a_write_with_no_snapshot_leaves_none_where_there_was_none(pg: World):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12, snapshot=False)
    stored = pg.saves.load(account, save)
    assert stored.snapshot is None and stored.info.commands == 12


def test_the_snapshot_is_replaced_forward_by_each_write_that_brings_one(pg: World):
    account, save = fresh(pg)
    at = grow(pg.saves, account, save, W, 0, 12)
    at = grow(pg.saves, account, save, W, at, 13)
    at = grow(pg.saves, account, save, W, at, 30)
    assert pg.saves.load(account, save).snapshot == Snapshot(30, wire(W, 30))


def test_a_write_with_no_snapshot_never_leaves_one_that_is_past_the_logs_end_or_is_not_the_state_at_its_position(pg: World):
    account, save = fresh(pg)
    at = grow(pg.saves, account, save, W, 0, 12)
    grow(pg.saves, account, save, W, at, 20, snapshot=False)
    stored = pg.saves.load(account, save)
    assert stored.info.commands == 20
    check_served(stored, W)


def test_a_refused_stale_write_leaves_the_log_and_the_snapshot_as_they_were(pg: World):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    with pytest.raises(Stale):
        grow(pg.saves, account, save, W, 5, 30)
    stored = pg.saves.load(account, save)
    assert stored.info.commands == 12
    assert stored.snapshot == Snapshot(12, wire(W, 12))


def test_a_build_older_than_the_saves_writer_cannot_change_its_snapshot(pg: World):
    account, save = fresh(pg)
    grow(pg.make_saves(5), account, save, W, 0, 12)
    with pytest.raises(Unavailable):
        grow(pg.make_saves(4), account, save, W, 12, 30)
    stored = pg.make_saves(5).load(account, save)
    assert stored.snapshot == Snapshot(12, wire(W, 12))


def test_a_newer_build_serves_the_snapshot_an_older_one_made(pg: World):
    """The digest, not the release number, is what a snapshot is read under (docs/decisions.md)."""
    account, save = fresh(pg)
    grow(pg.make_saves(5), account, save, W, 0, 12)
    assert pg.make_saves(6).load(account, save).snapshot == Snapshot(12, wire(W, 12))


def test_a_snapshot_is_not_served_to_a_build_with_other_rules_but_the_log_is(pg: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    with other_rules(tmp_path, monkeypatch, "other"):
        stored = pg.make_saves(1).load(account, save)
    assert stored.snapshot is None
    check_served(stored, W)
    assert stored.info.commands == 12


def test_the_build_that_made_a_snapshot_is_served_it_again_after_another_build_only_read(pg: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    with other_rules(tmp_path, monkeypatch, "other"):
        pg.make_saves(1).load(account, save)
    assert pg.make_saves(1).load(account, save).snapshot == Snapshot(12, wire(W, 12))


def test_a_build_with_other_rules_never_reads_a_snapshot_the_first_made_even_after_growing_the_log_itself(pg: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    with other_rules(tmp_path, monkeypatch, "other"):
        other = pg.make_saves(1)
        grow(other, account, save, W, 12, 20, snapshot=False)
        assert other.load(account, save).snapshot is None
        grow(other, account, save, W, 20, 25)
        assert other.load(account, save).snapshot == Snapshot(25, wire(W, 25))
    back = pg.make_saves(1).load(account, save)
    assert back.snapshot is None or back.snapshot == Snapshot(12, wire(W, 12))
    check_served(back, W)


def test_a_snapshot_that_somehow_stands_past_the_logs_end_is_not_served(pg: World):
    """Not reachable through `append`, whose snapshot is always at the log's length it makes; the docstring still promises
    "at most the log's length", so a row that says otherwise is not served."""
    account, save = fresh(pg)
    grow(pg.saves, account, save, W, 0, 12)
    assert pg.url is not None
    database = create_engine(pg.url.replace("postgresql://", "postgresql+psycopg://"))
    try:
        with database.begin() as conn:
            conn.execute(update(save_snapshots).values(position=13))
    finally:
        database.dispose()
    stored = pg.saves.load(account, save)
    assert stored.info.commands == 12
    assert stored.snapshot is None


def test_deleting_a_save_takes_its_snapshot_and_only_its_snapshot(pg: World):
    account, save = fresh(pg)
    other = pg.saves.create(account).save_id
    grow(pg.saves, account, save, W, 0, 12)
    grow(pg.saves, account, other, W, 0, 7)
    assert pg.url is not None
    database = create_engine(pg.url.replace("postgresql://", "postgresql+psycopg://"))
    try:
        with database.connect() as conn:
            assert conn.execute(select(func.count()).select_from(save_snapshots)).scalar_one() == 2
            pg.saves.delete(account, save)
            assert conn.execute(select(func.count()).select_from(save_snapshots)).scalar_one() == 1
            assert pg.saves.load(account, other).snapshot == Snapshot(7, wire(W, 7))
            pg.saves.delete(account, other)
            assert conn.execute(select(func.count()).select_from(save_snapshots)).scalar_one() == 0
    finally:
        database.dispose()


@pytest.mark.parametrize("seed", range(6))
def test_whatever_the_sequence_of_writes_and_builds_the_snapshot_served_is_one_the_log_gives(pg: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, seed: int):
    """A build with other rules writes the new game's state as its snapshot, which is wrong at every position past 0: the
    build that serves it would show a wrong state, and the first build must never be served it."""
    rng = random.Random(seed)
    w = walk(*WALKS[1])
    account, save = fresh(pg)
    at = 0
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
                pg.make_saves(1).append(account, save, at, commands(w, at, end), wire(w, 0))
            at = end
        else:
            at = grow(pg.saves, account, save, w, at, end, snapshot=roll < 0.85)
        stored = pg.saves.load(account, save)
        check_served(stored, w)
        assert stored.info.commands == at
