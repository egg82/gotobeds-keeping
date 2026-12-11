"""One world of accounts and saves, built over Postgres or over the in-memory fake, which the store-level tests share."""
from gotobeds_app import engine
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from gotobeds_app.accounts.interface import Accounts
from gotobeds_app.saves.interface import Command, Saves
from tests.guided import FIRST
from tests.pg import StepClock, load
from tests.saves_contract.fake import FakeAccounts, FakeSaves, Store


@dataclass
class World:
    clock: StepClock
    accounts: Accounts
    saves: Saves
    """A Saves at release 1."""
    make_saves: Callable[[int], Saves]
    """A new Saves at the given release, with its own connections when on Postgres."""
    url: str | None
    """The database, when there is one."""


def cmd(kind: str = "go", **payload: object) -> Command:
    return Command(kind, dict(payload))


FIRST_CMD = Command(*engine.to_wire(FIRST))
"""The guided First served as `tests/guided.py` serves it: the first command a log of this game can hold."""


def fake_world(clock: StepClock) -> World:
    store = Store()
    make: Callable[[int], Saves] = lambda release: FakeSaves(store, clock, release)
    return World(clock, FakeAccounts(store, clock), make(1), make, None)


def pg_world(url: str, clock: StepClock, closers: list[Callable[[], None]]) -> World:
    connect: Callable[[str], Any] = load("gotobeds_app.db.engine").connect
    pg_saves: Callable[..., Any] = load("gotobeds_app.saves.service").PgSaves
    pg_accounts: Callable[..., Any] = load("gotobeds_app.accounts.service").PgAccounts

    def make(release: int) -> Saves:
        db = connect(url)
        closers.append(db.close)
        return pg_saves(db.engine, clock, release, format=engine.FORMAT)

    db = connect(url)
    closers.append(db.close)
    return World(clock, pg_accounts(db.engine, clock), make(1), make, url)
