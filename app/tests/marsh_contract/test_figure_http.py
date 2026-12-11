"""Ebba's figure over HTTP: the state names the posts the window shows her at on day 7, the first clear morning, and
none once night falls or the fog is back (the rules: test_figure.py)."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]


def test_the_first_clear_morning_shows_her_at_the_far_post_and_the_night_and_fog_hide_her(make_client: Maker) -> None:
    save = Save(make_client)
    world = world_of(save)
    promise = engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea")  # her open commission holds the days to 13
    seed(save, lambda s: None if s.day == 7 else promise if engine.guided_open(s, world) else engine.EndSlot())
    state = save.state()
    assert (state["day"], state["slot"], state["weather"]) == (7, "morning", None)
    assert state["figures"] == [engine.FAR_POST]
    seed(save, lambda s: None if s.slot is engine.Slot.NIGHT else engine.EndSlot())
    assert save.state()["figures"] == []
    seed(save, lambda s: None if s.day == 8 else engine.EndSlot())
    state = save.state()
    assert (state["weather"], state["figures"]) == ("fog", [])
