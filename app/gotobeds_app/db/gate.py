"""A per-process bound on how many requests do one costly kind of work at once (a bulkhead): saves/service.py takes one
of its permits for a long load, through `unit.apart`, which gives the request's connection back first."""
import threading
from typing import Any

from psycopg_pool import ConnectionPool


class Gate:
    def __init__(self, pool: ConnectionPool[Any]) -> None:
        """As many permits as half the pool's connections (at least one): holders, one connection each, never hold
        more than that half, so every other request has the rest. More would buy nothing, since a process replays on
        one core and extra holders only share it. A taker waits no longer than a checkout does (the pool's timeout,
        read at each wait)."""
        self.size = max(1, pool.max_size // 2)
        self._pool = pool
        self._free = threading.BoundedSemaphore(self.size)

    def take(self) -> bool:
        """Whether a permit came within the wait."""
        return self._free.acquire(timeout=self._pool.timeout)

    def give_back(self) -> None:
        self._free.release()
