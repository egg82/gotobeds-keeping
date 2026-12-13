"""The lapsed browband First, called back over HTTP against the shipped content: the commission is off the ledger but the
working stays on the night listing (`tests/back_room_contract/test_browband_stays.py`), and sealing it answers like any
calling back."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app.services import shipped
from tests.api.seeded import seed, world_of
from tests.api.seeding.played import lapsed_stay
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
VISIT = "wat_teaches_calling"


def _lapsed_stay(make_client: Maker) -> Save:
    save = Save(make_client)
    seed(save, lapsed_stay(shipped(), world_of(save), VISIT))
    return save


def test_sealing_the_lapsed_browband_calls_it_and_says_the_reply(make_client: Maker) -> None:
    save = _lapsed_stay(make_client)
    work = [w for w in save.state()["call_work"] if w["visit"] == VISIT]
    assert [(w["name"], w["left_with_you"], w["let_go"] is not None) for w in work] == [("The mare's browband", "the mare's browband", True)]
    sent = save.send("call_back", {"visit": VISIT, "layers": ["water", "honey"]})
    assert sent.status_code == 200
    assert sent.json()["said"][0]["id"] == "browband_called"
    assert "browband" in [r["ring"] for r in sent.json()["state"]["wall"]]
