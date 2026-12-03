"""After a deploy each save's snapshot was made under another build's rules: the save's next request replays its whole
log once, and later requests start from the snapshot that read left (docs/decisions.md, "The game is deterministic;
chance decides flavour only"). Counted in commands replayed, never in time."""
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.pg import StepClock
from tests.saves_contract.world import pg_world
from tests.snapshot_contract.digest import other_rules
from tests.snapshot_contract.served import Served, served

AT = 20
pytestmark = pytest.mark.xfail(strict=True, reason="only a command writes a snapshot: every read replays the whole log")


@pytest.fixture
def save(make_client: Callable[[int], TestClient], db_url: str, clock: StepClock, tmp_path: Path,
         monkeypatch: pytest.MonkeyPatch) -> Iterator[Served]:
    """A save whose log of AT commands, and its snapshot, the build before this one wrote."""
    found = served(make_client)
    closers: list[Callable[[], None]] = []
    with other_rules(tmp_path, monkeypatch, "before"):
        found.plant(AT, found.wire_at(AT), store=pg_world(db_url, clock, closers).make_saves(1))
    yield found
    for close in closers:
        close()


@pytest.fixture
def replayed(monkeypatch: pytest.MonkeyPatch) -> list[int]:
    """How many commands each replay played, in order."""
    counts: list[int] = []
    real = engine.replay

    def counting(seed: int, commands: list[engine.Command], world: engine.World,
                 start: engine.State | None = None) -> engine.State:
        counts.append(len(commands))
        return real(seed, commands, world, start=start)

    monkeypatch.setattr(engine, "replay", counting)
    return counts


def test_after_a_deploy_a_saves_state_replays_its_log_once(save: Served, replayed: list[int]):
    for _ in range(3):
        save.state()
    assert replayed == [AT, 0, 0]


def test_after_a_deploy_the_saves_list_replays_each_log_once(save: Served, replayed: list[int]):
    for _ in range(3):
        assert save.client.get("/api/saves").status_code == 200
    assert replayed == [AT, 0, 0]
    save.state()
    assert replayed[-1] == 0
