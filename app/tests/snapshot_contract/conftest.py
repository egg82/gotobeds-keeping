from collections.abc import Callable, Iterator

import pytest

from gotobeds_app import engine
from tests.pg import StepClock
from tests.saves_contract.world import World, pg_world


@pytest.fixture
def pg(db_url: str, clock: StepClock) -> Iterator[World]:
    """Saves over Postgres: the fake keeps no snapshots, and what a snapshot is read under is the store's own business."""
    closers: list[Callable[[], None]] = []
    try:
        yield pg_world(db_url, clock, closers)
    finally:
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
