"""A place never stops a command: one whose building raises, or that does not read back as a PlaceView, is skipped and
logged by save and reason, and the command and its checkpoint still append. What a command writes (its commands, the
checkpoint and the place) commits together or not at all."""
import logging
from typing import Any

import psycopg
import pytest
from sqlalchemy import func, select

from gotobeds_app.api.place import views
from gotobeds_app.db.tables import save_checkpoints, save_commands, save_places
from gotobeds_app.saves.interface import Place
from tests.api.place.test_place_http import database, serve
from tests.api.test_make_http import Maker, Save


def counts(save: Save) -> tuple[int, int, int]:
    """The save's commands, checkpoint rows and place rows."""
    with database(save).engine.connect() as conn:
        found = [int(conn.scalar(select(func.count()).select_from(t).where(t.c.save_id == save.id)) or 0)
                 for t in (save_commands, save_checkpoints, save_places)]
    return found[0], found[1], found[2]


def _raises(*_: Any) -> Place:
    raise RuntimeError("a place that cannot be built")


def _malformed(save_id: int, found: Place | None, before: Any, after: Any, *_: Any) -> Place:
    return Place(position=after.turn, showing="anything", fields={"index": "not a line", "pages": "no"})


@pytest.mark.parametrize("plant,reason", [(_raises, "RuntimeError"), (_malformed, "ValidationError")])
def test_a_place_that_cannot_be_built_or_read_back_is_skipped_and_the_command_appends(
        make_client: Maker, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, plant: Any, reason: str):
    control = Save(make_client)
    serve(control)
    assert counts(control) == (1, 1, 1)
    save = Save(make_client)
    monkeypatch.setattr(views, "built_place", plant)
    caplog.set_level(logging.INFO)
    result = serve(save)
    assert counts(save) == (1, 1, 0)
    assert result["place"]["after"] == 1 and result["place"]["index"] == 0
    [line] = [getattr(r, "fields", {}) for r in caplog.records if r.getMessage() == "save.place_skipped"]
    assert (line["save"], line["position"], line["reason"]) == (save.id, 1, reason)


def test_a_stored_place_that_no_longer_reads_opens_at_the_start_and_never_stops_the_next_command(make_client: Maker):
    save = Save(make_client)
    serve(save)
    with database(save).engine.begin() as conn:
        conn.execute(save_places.update().values(place={"index": "broken"}))
    assert save.client.get(f"/api/saves/{save.id}/place").json()["index"] == 0
    assert save.send("next").status_code == 200
    assert counts(save) == (2, 1, 1)


def test_a_command_whose_checkpoint_cannot_be_written_writes_neither_its_commands_nor_its_place(
        make_client: Maker, db_url: str):
    save = Save(make_client)
    serve(save)
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("CREATE FUNCTION refuse() RETURNS trigger LANGUAGE plpgsql AS "
                     "$$ BEGIN RAISE EXCEPTION 'planted'; END $$")
        conn.execute("CREATE TRIGGER refuse BEFORE UPDATE ON save_checkpoints FOR EACH ROW EXECUTE FUNCTION refuse()")
    with pytest.raises(Exception, match="planted"):
        save.send("next")
    assert counts(save) == (1, 1, 1)
    with psycopg.connect(db_url, autocommit=True) as conn:
        conn.execute("DROP TRIGGER refuse ON save_checkpoints")
        position = conn.execute("SELECT position FROM save_places WHERE save_id = %s", (save.id,)).fetchone()
    assert position == (1,)
    assert save.send("next").status_code == 200 and counts(save) == (2, 1, 1)
