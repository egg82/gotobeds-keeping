from collections.abc import Callable, Iterator

import pytest

from tests.pg import StepClock
from tests.saves_contract.world import World, pg_world


@pytest.fixture
def pgw(db_url: str, clock: StepClock) -> Iterator[World]:
    """The real Postgres-backed accounts service on its own database, with the step clock the service was given."""
    closers: list[Callable[[], None]] = []
    try:
        yield pg_world(db_url, clock, closers)
    finally:
        for close in closers:
            close()
