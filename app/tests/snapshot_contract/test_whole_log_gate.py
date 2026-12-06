"""Whole-log loads are bounded per process, so one account's many cannot take every pooled connection: another player's
read still gets one, and a load waiting its turn holds none. Counted in responses, in loads holding a connection at once
and in requests refused for want of a connection, never in time."""
import json
import logging
import threading
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from typing import Any

import psycopg
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.db import saves as rows
from gotobeds_app.db.gate import Gate

ORIGIN = {"Origin": "https://testserver"}
LONG = 200
"""Commands in the long save's log, which has no snapshot: every read of it fetches and replays them all."""
READS = 6
"""Concurrent reads of the long save: more than the app's pool holds connections (4)."""


class Held:
    """Holds each whole-log fetch, inside its connection, until released; counts how many are held at once."""

    def __init__(self) -> None:
        self.cond = threading.Condition()
        self.held = self.peak = self.arrived = 0
        self.answered: list[int] = []
        self.release = threading.Event()

    def wrap(self, real: Callable[..., Any]) -> Callable[..., Any]:
        def holding(*args: Any, **kwargs: Any) -> Any:
            found = real(*args, **kwargs)
            if found is None or len(found[1]) < LONG:
                return found
            with self.cond:
                self.held += 1
                self.peak = max(self.peak, self.held)
                self.cond.notify_all()
            self.release.wait(10)
            with self.cond:
                self.held -= 1
            return found
        return holding

    def at_gate(self, real: Callable[..., bool]) -> Callable[..., bool]:
        """Counts each load that has given its connection back and come to ask the gate for a turn."""
        def asking(gate: Gate) -> bool:
            with self.cond:
                self.arrived += 1
                self.cond.notify_all()
            return real(gate)
        return asking

    def arrivals(self, n: int, refused: Callable[[], bool]) -> None:
        """Waits for `n` loads at the gate, or for one that was refused a connection before it got there."""
        with self.cond:
            assert self.cond.wait_for(lambda: self.arrived == n or refused(), 10)

    def answer(self, status: int) -> None:
        with self.cond:
            self.answered.append(status)
            self.cond.notify_all()

    def settled(self) -> bool:
        """Every read of the long save is either held in its fetch or answered."""
        with self.cond:
            return self.cond.wait_for(lambda: self.held + len(self.answered) == READS, 10)


def _long_save(client: TestClient, db_url: str) -> int:
    save_id = client.post("/api/saves", headers=ORIGIN).json()["save_id"]
    on, off = (json.dumps(engine.to_wire(engine.IntroduceShop(v))[1]) for v in (True, False))
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("INSERT INTO save_commands (save_id, position, kind, payload) SELECT %(s)s, g, 'introduce_shop',"
                     " CASE WHEN g %% 2 = 0 THEN %(on)s::jsonb ELSE %(off)s::jsonb END FROM generate_series(0, %(n)s - 1) AS g",
                     {"s": save_id, "n": LONG, "on": on, "off": off})
        conn.execute("UPDATE saves SET commands = %(n)s WHERE id = %(s)s", {"s": save_id, "n": LONG})
    _unsnapshot(db_url, save_id)
    return save_id


def _unsnapshot(db_url: str, save_id: int) -> None:
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("DELETE FROM save_snapshots WHERE save_id = %(s)s", {"s": save_id})


def test_many_whole_log_loads_leave_another_players_read_a_connection(
        make_client: Callable[[int], TestClient], db_url: str, monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture):
    loader = make_client(1)
    app = loader.app
    assert isinstance(app, FastAPI)
    app.state.database.pool.timeout = 0.1   # a load refused for want of a turn gives up after this wait
    long_id = _long_save(loader, db_url)
    other = TestClient(app, base_url="https://testserver")
    other_id = other.post("/api/saves", headers=ORIGIN).json()["save_id"]
    held = Held()

    def starved() -> int:
        return sum(1 for r in caplog.records if r.getMessage() == "db.failover"
                   and getattr(r, "fields", {}).get("kind") == "no_connection")
    caplog.set_level(logging.WARNING, logger="gotobeds.db")
    monkeypatch.setattr(rows, "with_commands", held.wrap(rows.with_commands))
    monkeypatch.setattr(Gate, "take", held.at_gate(Gate.take))

    def read(_: int) -> None:
        held.answer(loader.get(f"/api/saves/{long_id}/state").status_code)

    with ThreadPoolExecutor(READS) as pool:
        futures: list[Future[None]] = []
        for i in range(READS):   # one load at a time reaches the gate, so no checkout ever waits on the 0.1 s pool timeout
            futures.append(pool.submit(read, i))
            held.arrivals(i + 1, lambda: starved() > 0)
        assert held.settled()
        ordinary = other.get(f"/api/saves/{other_id}/state").status_code
        held.release.set()
        for f in futures:
            f.result()
    unavailable = held.answered.count(503)
    bound = app.state.database.pool.max_size // 2
    assert sorted(set(held.answered)) <= [200, 503] and held.peak >= 1
    assert (ordinary, held.peak, unavailable, starved()) == (200, bound, READS - bound, 0), (ordinary, held.peak, unavailable, starved())
    _unsnapshot(db_url, long_id)
    assert loader.get(f"/api/saves/{long_id}/state").status_code == 200   # the finished loads gave their turns back
