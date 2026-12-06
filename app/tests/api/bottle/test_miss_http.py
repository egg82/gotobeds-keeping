"""A folk bottle that misses, over HTTP on the shipped content (docs/decisions/principles.md, "A refused seal at the counter
is the asker's to answer"): 422 `uncalled` carrying the asker's line, nothing written; the winning seal then concludes."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.services import shipped
from tests.api.seeded import seed
from tests.api.test_make_http import Save

WORLD = shipped().world()
Maker = Callable[[int], TestClient]


def test_a_miss_carries_the_askers_line_and_writes_nothing_then_the_winning_seal_concludes(make_client: Maker) -> None:
    save = Save(make_client)
    seed(save, lambda s: None if engine.counter(s, WORLD) == "hob_bottle" else engine.EndSlot())
    before = save.state()
    miss = save.send("daylight", {"visit": "hob_bottle", "plan": ["own_water", "honey", "pins"][:1]})
    body = miss.json()
    assert (miss.status_code, body["error"], body["line"]["id"], body["line"]["speaker"]["id"]) == (422, "uncalled", "hob_bottle_miss", "hob")
    assert save.state() == before
    won = save.send("daylight", {"visit": "hob_bottle", "plan": ["own_water", "pins", "honey"]})
    assert won.status_code == 200 and won.json()["state"]["counter"] is None
    refused = save.send("daylight", {"visit": "hob_bottle", "plan": ["own_water"]})
    assert (refused.status_code, refused.json()) == (422, {"error": "not_here"})
