"""A save over HTTP with its log and snapshot planted through the store, and the build serving it."""
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from gotobeds_app import engine
from gotobeds_app.db.tables import saves
from gotobeds_app.saves.interface import Json, Saves, Stored
from gotobeds_app.services import Services
from tests.snapshot_contract.runs import Walk, walk
from tests.snapshot_contract.store import commands, wire

ORIGIN = {"Origin": "https://testserver"}
PLAYER = ("diligent", 30)


@dataclass
class Served:
    client: TestClient
    id: int
    account: int
    store: Saves
    walk: Walk
    """The walk played from this save's own seed, so its states are the ones the API must give."""

    def stored(self) -> Stored:
        return self.store.load(self.account, self.id)

    def plant(self, end: int, snapshot: Json | None, start: int = 0, store: Saves | None = None) -> None:
        (store or self.store).append(self.account, self.id, start, commands(self.walk, start, end), snapshot)

    def state(self) -> Any:
        got = self.client.get(f"/api/saves/{self.id}/state")
        assert got.status_code == 200
        return got.json()

    def send(self, at: int) -> Any:
        kind, payload = engine.to_wire(self.walk.log[at])
        sent = self.client.post(f"/api/saves/{self.id}/commands", headers=ORIGIN, json={"after": at, "kind": kind, "payload": payload})
        assert sent.status_code == 200, sent.text
        return sent.json()

    def wire_at(self, k: int) -> Json:
        return wire(self.walk, k)

    def seen(self, view: Any) -> tuple[Any, ...]:
        return (view["commands"], view["day"], view["slot"], view["hours_left"])

    def should_see(self, k: int) -> tuple[Any, ...]:
        """What the state after the first k commands shows of the view's own fields."""
        state = self.walk.states[k]
        return (k, state.day, state.slot.value, state.hours_left)

    def far_from(self, k: int) -> int:
        """A point of the walk whose state shows something else than the state at k does."""
        return next(j for j in range(len(self.walk.states)) if self.should_see(j)[1:] != self.should_see(k)[1:])


def served(make_client: Callable[[int], TestClient]) -> Served:
    client = make_client(1)
    save_id = client.post("/api/saves", headers=ORIGIN).json()["save_id"]
    app = client.app
    assert isinstance(app, FastAPI)
    services: Services = app.state.services
    with app.state.database.engine.connect() as conn:
        account = conn.execute(select(saves.c.account_id).where(saves.c.id == save_id)).scalar_one()
    seed = services.saves.load(account, save_id).seed
    return Served(client, save_id, account, services.saves, walk(seed, *PLAYER))
