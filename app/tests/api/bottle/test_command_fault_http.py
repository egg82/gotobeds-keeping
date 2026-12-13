"""A command that answers 500 leaves the save as it was, so the client's line "Nothing has changed" is true (#1018).
What guarantees it is `SavesService.append` (saves/service.py): the log rows, checkpoint and place of one command are
written in one transaction, and everything that can fault in `post_command` before the response is built runs before
that write or inside it. Each fault is injected at a point further in, through the real route."""
from collections.abc import Callable
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from gotobeds_app.api import play_routes
from gotobeds_app.db import saves as rows
from gotobeds_app.db.engine import Database
from gotobeds_app.db.tables import save_checkpoints, save_commands, save_places, save_snapshots, saves
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
STORED = (saves, save_commands, save_snapshots, save_checkpoints, save_places)


def _stored(save: Save) -> list[list[Any]]:
    app: Any = save.client.app
    database: Database = app.state.database
    with database.engine.connect() as conn:
        return [sorted(map(tuple, conn.execute(select(t).where(t.c.save_id == save.id if "save_id" in t.c else t.c.id == save.id)))) for t in STORED]


def _quiet(save: Save) -> Save:
    """The same save through a client that answers a fault as the 500 a player gets, instead of raising it in the test."""
    quiet = TestClient(save.client.app, base_url="https://testserver", raise_server_exceptions=False, cookies=save.client.cookies)
    return Save.of(quiet, save.id)


def _boom(*_: object, **__: object) -> None:
    raise RuntimeError("fault")


def test_a_fault_after_the_engine_applied_the_command_writes_nothing(make_client: Maker, monkeypatch: pytest.MonkeyPatch) -> None:
    save = _quiet(Save(make_client))
    before = _stored(save)
    monkeypatch.setattr(play_routes, "said_lines", _boom)
    assert save.promise_first().status_code == 500
    monkeypatch.undo()
    assert _stored(save) == before
    assert save.promise_first().status_code == 200


def test_a_fault_inside_the_write_after_the_rows_went_in_writes_nothing(make_client: Maker, monkeypatch: pytest.MonkeyPatch) -> None:
    save = _quiet(Save(make_client))
    before = _stored(save)
    real = rows.append

    def append_then_fault(*args: Any, **kwargs: Any) -> None:
        real(*args, **kwargs)
        raise RuntimeError("fault")

    monkeypatch.setattr(rows, "append", append_then_fault)
    assert save.promise_first().status_code == 500
    monkeypatch.undo()
    assert _stored(save) == before
    assert save.promise_first().status_code == 200


def test_a_fault_after_the_write_has_kept_the_command(make_client: Maker, monkeypatch: pytest.MonkeyPatch) -> None:
    """The one path where a 500 does not mean nothing changed: building the response after the commit."""
    save = _quiet(Save(make_client))
    before = _stored(save)
    monkeypatch.setattr(play_routes, "state_view", _boom)
    assert save.promise_first().status_code == 500
    monkeypatch.undo()
    assert _stored(save) != before
