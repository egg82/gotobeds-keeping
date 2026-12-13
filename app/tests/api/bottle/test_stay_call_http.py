"""The lapsed browband First, called back over HTTP against the shipped content: the commission is off the ledger but the
working stays on the night listing (`tests/back_room_contract/test_browband_stays.py`), and sealing it answers like any
calling back."""
import random
from collections.abc import Callable
from itertools import chain

from fastapi.testclient import TestClient

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.sim.players import PLAYERS, every_command
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]
VISIT = "wat_teaches_calling"


def _lapsed_stay(make_client: Maker) -> Save:
    save = Save(make_client)
    world, library, rng = world_of(save), shipped(), random.Random(1)

    def step(state: engine.State) -> engine.Command | None:
        if state.slot is engine.Slot.NIGHT and any(w.visit == VISIT and w.stays_until for w in engine.call_work(state, world)):
            return None
        for command in chain([PLAYERS["diligent"](state, library, world, rng)], every_command(state, library, world)):
            try:
                engine.apply(state, command, world)
            except engine.Refused:
                continue
            return engine.EndSlot() if isinstance(command, engine.CallBack) and command.visit == VISIT else command
        raise AssertionError("no command is accepted")

    seed(save, step)
    return save


def test_sealing_the_lapsed_browband_calls_it_and_says_the_reply(make_client: Maker) -> None:
    save = _lapsed_stay(make_client)
    sent = save.send("call_back", {"visit": VISIT, "layers": ["water", "honey"]})
    assert sent.status_code == 200
    assert sent.json()["said"][0]["id"] == "browband_called"
    assert "browband" in [r["ring"] for r in sent.json()["state"]["wall"]]
