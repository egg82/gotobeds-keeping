"""The screens a place keeps open over the counter (api/place/screens.py): the page writes what it shows, a reload reads
it back, a command's place opens none, and a screen that is not one of the shapes, or stands where it cannot, is refused
without touching what was kept."""
from typing import Any

from sqlalchemy import select, update

from gotobeds_app.db.tables import save_places
from tests.api.place.test_place_http import START, W, database, place, serve
from tests.api.test_make_http import Maker, Save

THREADING = [{"screen": "back_room", "table": "said"},
             {"screen": "threading", "visit": "wat_kit_renewal", "ring": ["tooth", None, None, None], "picked": "bit",
              "walked": False}]


def stored(field: str, value: object, save: Save) -> None:
    """Sets `field` of the save's stored place to `value`, or drops it for None, as an older or broken build left it."""
    with database(save).engine.begin() as conn:
        kept = dict(conn.execute(select(save_places.c.place)).scalar_one())
        kept.pop(field, None)
        conn.execute(update(save_places).values(place=kept if value is None else {**kept, field: value}))


def write(save: Save, after: int, screens: list[dict[str, Any]]) -> int:
    body = {"after": after, "index": 0, "pages": False, "screens": screens}
    return save.client.post(f"/api/saves/{save.id}/place", headers=W, json=body).status_code


def test_the_screens_written_come_back_with_the_place(make_client: Maker):
    save = Save(make_client)
    assert write(save, 0, THREADING) == 204
    assert place(save)["screens"] == THREADING
    diagnosis = [{"screen": "diagnosis", "visit": "bryony_gran_tired", "marks": {"bryony_yawning": "yes"},
                  "condition": "gran_tired", "remedy": None, "walked": False}]
    assert write(save, 0, diagnosis) == 204, "the last write wins"
    assert place(save)["screens"] == diagnosis
    assert write(save, 0, []) == 204
    assert place(save)["screens"] == []


def test_each_screen_reads_back_with_its_defaults(make_client: Maker):
    save = Save(make_client)
    assert write(save, 0, [{"screen": "grimoire", "section": 2, "page": 3}]) == 204
    assert place(save)["screens"] == [{"screen": "grimoire", "section": 2, "page": 3}]
    assert write(save, 0, [{"screen": "back_room"}, {"screen": "bottle", "visit": "v", "plan": ["water", "honey"]}]) == 204
    assert place(save)["screens"] == [{"screen": "back_room", "table": None},
                                      {"screen": "bottle", "visit": "v", "plan": ["water", "honey"], "walked": False}]
    assert write(save, 0, [{"screen": "shelves", "lifted": {"shelf": "door", "at": 2}}]) == 204
    assert place(save)["screens"] == [{"screen": "shelves", "orders": {}, "lifted": {"shelf": "door", "at": 2}}]
    assert write(save, 0, [{"screen": "opening"}]) == 204
    assert place(save)["screens"] == [{"screen": "opening", "index": 0}]


def test_a_command_opens_no_screen(make_client: Maker):
    save = Save(make_client)
    write(save, 0, [{"screen": "calendar", "wait": "carter"}])
    result = serve(save)
    assert result["place"]["screens"] == [] and place(save)["screens"] == []


def test_a_screen_that_is_not_one_of_the_shapes_is_refused_and_the_kept_place_stands(make_client: Maker):
    save = Save(make_client)
    write(save, 0, [{"screen": "window"}])
    refused = [
        [{"screen": "cellar"}],
        [{"screen": "unthreading", "visit": "wat_kit_renewal", "plan": ["water"]}],
        [{"screen": "calendar"}, {"screen": "window"}],
        [{"screen": "back_room"}, {"screen": "shelves"}],
        [{"screen": "back_room"}, {"screen": "jars"}, {"screen": "jars"}],
        [{"screen": "diagnosis", "visit": "bryony_gran_tired", "marks": {"bryony_yawning": "maybe"}}],
        [{"screen": "grimoire", "page": -1}],
        [{"screen": "back_room"}, {"screen": "unthreading", "visit": "v", "plan": ["a b"]}],
        [{"screen": "back_room"}, {"screen": "bottle", "visit": "v", "plan": ["water"] * 33}],
    ]
    for screens in refused:
        assert write(save, 0, screens) == 422, screens
    assert place(save)["screens"] == [{"screen": "window"}]


def test_a_place_kept_before_screens_were_reads_with_none_open(make_client: Maker):
    save = Save(make_client)
    write(save, 0, [{"screen": "window"}])
    stored("screens", None, save)
    assert place(save) == {"after": 0, **START}


def test_a_stored_screen_that_no_longer_reads_falls_back_to_the_start(make_client: Maker):
    save = Save(make_client)
    write(save, 0, [{"screen": "window"}])
    stored("screens", [{"screen": "cellar"}], save)
    assert place(save) == {"after": 0, **START}


def test_a_rings_sheet_is_kept_over_the_back_room_by_its_ring_or_its_visit(make_client: Maker):
    save = Save(make_client)
    renewal = [{"screen": "back_room", "table": None}, {"screen": "ring_sheet", "ring": "kit", "visit": None}]
    releasing = [{"screen": "back_room", "table": "said"}, {"screen": "ring_sheet", "ring": "almswoman", "visit": "wat_alms_release"}]
    for screens in (renewal, releasing):
        assert write(save, 0, screens) == 204
        assert place(save)["screens"] == screens
    assert write(save, 0, [{"screen": "ring_sheet", "ring": "kit"}]) == 422, "it opens over the back room, not the counter"
    assert write(save, 0, [{"screen": "back_room"}, {"screen": "ring_sheet"}]) == 422, "it names its ring"
    assert place(save)["screens"] == releasing
