"""After a deploy each save's checkpoint was written under another build's rules: requests start from it and replay
nothing. One this build cannot read costs the save's next request its whole log once, and later requests start from the
snapshot that read left (docs/decisions/days.md, "The game is deterministic; chance decides flavour only"). Counted in
commands replayed, never in time."""
from collections.abc import Callable, Iterator
from pathlib import Path

import psycopg
import pytest
from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.pg import StepClock
from tests.saves_contract.world import pg_world
from tests.snapshot_contract.digest import other_rules
from tests.snapshot_contract.served import Served, served

AT = 20


@pytest.fixture
def save(make_client: Callable[[int], TestClient], db_url: str, clock: StepClock, tmp_path: Path,
         monkeypatch: pytest.MonkeyPatch) -> Iterator[Served]:
    """A save whose log of AT commands, and its checkpoint, the build before this one wrote."""
    found = served(make_client)
    closers: list[Callable[[], None]] = []
    with other_rules(tmp_path, monkeypatch, "before"):
        found.plant(AT, found.wire_at(AT), store=pg_world(db_url, clock, closers).make_saves(1))
    yield found
    for close in closers:
        close()


@pytest.fixture
def unreadable(save: Served, db_url: str) -> Served:
    """The save, its checkpoint at a format this build cannot read."""
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("UPDATE save_checkpoints SET format = %s", (engine.FORMAT + 1,))
    return save


def test_after_a_deploy_a_saves_state_starts_from_its_checkpoint(save: Served, replayed: list[int]):
    for _ in range(3):
        assert save.seen(save.state()) == save.should_see(AT)
    assert replayed == [0, 0, 0]


def test_after_a_deploy_the_saves_list_starts_each_save_from_its_checkpoint(save: Served, replayed: list[int]):
    for _ in range(3):
        assert save.client.get("/api/saves").status_code == 200
    assert replayed == [0, 0, 0]


def test_a_checkpoint_this_build_cannot_read_costs_one_whole_log_replay(unreadable: Served, replayed: list[int]):
    for _ in range(3):
        assert unreadable.seen(unreadable.state()) == unreadable.should_see(AT)
    assert replayed == [AT, 0, 0]


def test_the_list_too_replays_an_unreadable_checkpoints_log_once(unreadable: Served, replayed: list[int]):
    for _ in range(3):
        assert unreadable.client.get("/api/saves").status_code == 200
    assert replayed == [AT, 0, 0]
    unreadable.state()
    assert replayed[-1] == 0
