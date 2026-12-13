"""Each of Wat's three Coldhythe releasings, promised at the counter on day 40, can be done over HTTP that night: the
night lists it workable, its case table opens, and an `unthread` the case's solver wins releases the ring."""
from collections.abc import Callable

import pytest
from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.minigames.ring import unthread
from gotobeds_app.services import shipped
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
VISIT = "wat_sedge_rings"


@pytest.mark.parametrize("outcome", ["ferry_release", "alms_release", "girl_release"])
def test_a_promised_coldhythe_releasing_can_be_done_that_night(make_client: Maker, outcome: str) -> None:
    save = Save(make_client)
    world = world_of(save)
    seed(save, lambda s: None if engine.counter(s, world) == VISIT else engine.EndSlot())
    case = world.content.visit_by_id[VISIT].case or ""
    remedies = {r: c for c, rs in shipped().cases[case].treats.items() for r in rs}
    served = save.send("serve", {"visit": VISIT, "condition": remedies[outcome], "remedy": outcome})
    assert served.status_code == 200, served.json()
    while save.state()["slot"] != "night":
        assert save.send("end_slot").status_code == 200
    [work] = save.state()["release_work"]
    assert work["workable"] is True
    table = save.client.get(f"/api/saves/{save.id}/unthreadings/{work['release']}")
    assert table.status_code == 200
    plan = unthread.winners(shipped().unthreadings[work["release"]].case)[0]
    done = save.send("unthread", {"visit": VISIT, "charms": list(plan)})
    assert done.status_code == 200, done.json()
    assert work["ring"] not in [r["ring"] for r in done.json()["state"]["wall"]]
