"""Keeping what a command earned (api/views/achievements.py, `keep_earned`), on the back-room releasing fixture with jars
of its own: every command records the save's whole earned set, so a jar a failed write left out is recorded by the next
command, and recording it costs a command no more round trips than the shelf needs."""
from collections.abc import Generator, Sequence
from dataclasses import replace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from gotobeds_app.accounts.achievements import Achievements, Held
from gotobeds_app.accounts.interface import AccountsUnavailable
from gotobeds_app.api.app import create_app
from tests.achievements_contract.test_http import jarred, shelf_of
from tests.api.test_make_http import Maker, Save
from tests.db.wire import Wire, wired


def _earn(save: Save) -> None:
    """Sends the commands that earn the released jar; the last one earns it."""
    assert save.send("serve", {"visit": "v_pat", "condition": "c1", "remedy": "renew"}).status_code == 200
    while save.state()["slot"] != "night":
        assert save.send("end_slot").status_code == 200
    assert save.send("unthread", {"visit": "v_pat", "charms": ["lead"]}).status_code == 200


class FailingOnce:
    """The account's achievements, whose first record fails as a lost database would."""

    def __init__(self, real: Achievements) -> None:
        self.real, self.failed = real, False

    def record(self, account_id: int, ids: Sequence[str]) -> list[str]:
        if ids and not self.failed:
            self.failed = True
            raise AccountsUnavailable()
        return self.real.record(account_id, ids)

    def earned(self, account_id: int) -> dict[str, Held]:
        return self.real.earned(account_id)

    def see(self, account_id: int, ids: Sequence[str]) -> None:
        self.real.see(account_id, ids)


def test_a_jar_a_failed_write_left_out_is_recorded_by_the_next_command(make_client: Maker) -> None:
    save = jarred(make_client)
    app = save.client.app
    assert isinstance(app, FastAPI)
    failing = FailingOnce(app.state.services.achievements)
    app.state.services = replace(app.state.services, achievements=failing)
    _earn(save)
    assert failing.failed and [j["earned"] for j in shelf_of(save)] == [False, False, False]
    assert save.send("end_slot").status_code == 200
    assert [j["earned"] for j in shelf_of(save)] == [True, False, False]


@pytest.fixture
def through_wire(db_url: str, monkeypatch: pytest.MonkeyPatch) -> Generator[tuple[Wire, Maker]]:
    """API clients whose every database round trip passes through one Wire."""
    with wired(db_url) as (wire, url):
        monkeypatch.setenv("DATABASE_URL", url)
        opened: list[TestClient] = []

        def make(release: int = 1) -> TestClient:
            monkeypatch.setenv("BUILD_RELEASE", str(release))
            opened.append(TestClient(create_app(), base_url="https://testserver").__enter__())
            return opened[-1]

        yield wire, make
        for client in opened:
            client.__exit__(None, None, None)


@pytest.mark.xfail(strict=True, reason="12 today: the jars' insert has a transaction of its own, and the last command's "
                   "time is a SELECT of its own")
def test_a_command_on_a_save_holding_a_jar_costs_nine_round_trips(through_wire: tuple[Wire, Maker]) -> None:
    """The pool's check, the session, the load; BEGIN, the lock, the command, the count and snapshot, COMMIT; the jars."""
    wire, make = through_wire
    save = jarred(make)
    _earn(save)
    wire.take()
    assert save.send("end_slot").status_code == 200
    trips = wire.take()
    assert len(trips) == 9, trips
