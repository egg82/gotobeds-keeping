"""Checkpoint contract over HTTP: a command leaves the save's checkpoint for the log it made, and a read starts from it,
whatever build wrote it; with none, or one this build cannot read, the whole log is replayed from the seed
(docs/decisions/days.md, "The game is deterministic; chance decides flavour only")."""
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.db.engine import Database
from gotobeds_app.db.tables import save_checkpoints
from gotobeds_app.saves.interface import Saves, Snapshot
from sqlalchemy import func, select
from tests.pg import StepClock
from tests.saves_contract.world import pg_world
from tests.snapshot_contract.digest import other_rules
from tests.snapshot_contract.served import ORIGIN, Served, served

Maker = Callable[[int], TestClient]
AT = 20
"""Where the planted log ends."""


@pytest.fixture
def save(make_client: Maker) -> Served:
    return served(make_client)


@pytest.fixture
def another_build(db_url: str, clock: StepClock) -> Iterator[Callable[[], Saves]]:
    closers: list[Callable[[], None]] = []
    yield lambda: pg_world(db_url, clock, closers).make_saves(1)
    for close in closers:
        close()


def check_serves_and_heals(save: Served) -> None:
    """The state is the whole log's, the next command's answer is the one after it, and that command leaves the
    checkpoint for the log it made."""
    assert save.seen(save.state()) == save.should_see(AT)
    assert save.seen(save.send(AT)["state"]) == save.should_see(AT + 1)
    assert save.stored().snapshot == Snapshot(AT + 1, save.wire_at(AT + 1), engine.FORMAT)


def test_the_walk_the_tests_judge_by_shows_something_different_at_each_end_of_the_log(save: Served):
    assert save.should_see(AT)[1:] != save.should_see(save.far_from(AT))[1:]
    assert len(save.walk.log) > AT + 1


def test_a_snapshot_at_the_logs_end_serves_that_state_and_the_next_command_leaves_a_new_one(save: Served):
    save.plant(AT, save.wire_at(AT))
    check_serves_and_heals(save)


def test_with_no_snapshot_the_whole_log_is_replayed_and_the_next_command_leaves_one(save: Served):
    save.plant(AT, None)
    assert save.stored().snapshot is None
    check_serves_and_heals(save)


def test_a_snapshot_behind_the_logs_end_serves_the_state_of_the_whole_log(save: Served):
    save.plant(AT - 8, save.wire_at(AT - 8))
    save.plant(AT, None, start=AT - 8)
    assert save.stored().snapshot == Snapshot(AT - 8, save.wire_at(AT - 8), engine.FORMAT)
    check_serves_and_heals(save)


def test_a_checkpoint_another_builds_rules_wrote_is_the_truth_even_where_this_builds_replay_would_differ(
        save: Served, another_build: Callable[[], Saves], tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The other build's state stands in for one its rules gave and these would not: it is what is served."""
    far = save.far_from(AT)
    with other_rules(tmp_path, monkeypatch, "other"):
        save.plant(AT, save.wire_at(far), store=another_build())
    assert save.stored().snapshot == Snapshot(AT, save.wire_at(far), engine.FORMAT)
    assert save.seen(save.state()) == save.should_see(far)


BAD_SHAPES = ("empty", "seed only", "a key missing", "a key added", "a number as text", "a list as text", "null for a number")


def bad_shape(save: Served, which: str) -> dict[str, object]:
    wire = dict(save.wire_at(AT))
    return {
        "empty": {},
        "seed only": {"seed": wire["seed"]},
        "a key missing": {k: v for k, v in wire.items() if k != "hours_left"},
        "a key added": {**wire, "extra": 1},
        "a number as text": {**wire, "day": "7"},
        "a list as text": {**wire, "stock": "none"},
        "null for a number": {**wire, "turn": None},
    }[which]


@pytest.mark.parametrize("which", BAD_SHAPES)
def test_a_snapshot_of_the_wrong_shape_never_makes_the_save_unplayable_or_shows_a_state(save: Served, which: str):
    """Refused at the write, or never trusted at the read with the log replayed: the contract does not say which
    (notes.txt, question 1); either way the player's save plays on."""
    try:
        save.plant(AT, bad_shape(save, which))
    except ValueError:
        assert save.stored().info.commands == 0 and save.stored().snapshot is None
        save.plant(AT, None)
    check_serves_and_heals(save)


def test_deleting_a_save_over_http_takes_its_checkpoint(save: Served):
    save.plant(AT, save.wire_at(AT))
    app = save.client.app
    assert isinstance(app, FastAPI)
    database: Database = app.state.database

    def rows() -> int:
        with database.engine.connect() as conn:
            return conn.scalar(select(func.count()).select_from(save_checkpoints)) or 0

    assert rows() == 1
    assert save.client.delete(f"/api/saves/{save.id}", headers=ORIGIN).status_code == 204
    assert rows() == 0
