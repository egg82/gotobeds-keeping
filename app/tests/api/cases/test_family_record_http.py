"""Amos's green knee case shows his knee's record from the grimoire under "They've brought it to you before"
(docs/decisions/counter.md, "A row can be answered from the book"): empty before his knee has come, and the record once
it has been served; no other row carries one."""
from collections.abc import Callable
from typing import Any

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
CASE = "amos_ache_rheumatism_green"
VISIT = "amos_ache_rheumatism"
ENTRY = f"case_{VISIT}"


def rows(save: Save) -> list[dict[str, Any]]:
    return save.client.get(f"/api/saves/{save.id}/cases/{CASE}").json()["features"]


def test_the_book_row_shows_the_knees_record_once_it_is_written(make_client: Maker) -> None:
    save = Save(make_client)
    swollen, damp, book = rows(save)
    assert swollen["record"] is None and damp["record"] is None
    assert book["id"] == "brought_before" and book["record"] == {"asked": None, "written": None, "record": None}
    world = world_of(save)

    def step(s: engine.State) -> engine.Command | None:
        if ENTRY in dict(s.learned) or s.day > 72:
            return None
        here = engine.counter(s, world)
        if here == VISIT:
            return engine.Serve(VISIT, "rheumatism", "willow")
        return engine.EndSlot() if here is None else engine.Next()

    state = seed(save, step)
    assert ENTRY in dict(state.learned), "Amos's thaw knee came by the end of thaw"
    record = rows(save)[2]["record"]
    assert record["asked"].startswith("Amos thought he had sprained his knee")
    assert record["written"]["day"] == dict(state.learned)[ENTRY]
    assert record["record"]["lines"][:2] == ["Found: Rheumatism", "Made up willow-bark tea for rheumatism."]
