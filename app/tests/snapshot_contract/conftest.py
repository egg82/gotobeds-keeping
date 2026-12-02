from collections.abc import Callable, Iterator

import pytest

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
