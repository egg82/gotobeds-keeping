"""The water mark over HTTP: Wat's threading says beforehand that it sticks the next chalk, and once it is tied the next
Saturday's reading repeats the number before it."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed, world_of
from tests.api.test_back_room_http import VISIT
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]


def test_a_keeping_says_it_sticks_the_next_chalk_and_then_does(make_client: Maker) -> None:
    save = Save(make_client)
    save.send("serve", {"visit": "bryony_gran_tired", "condition": "bryony_sleepless", "remedy": "sleep_tea"})
    seed(save, lambda s: None if engine.counter(s, world_of(save)) == VISIT else engine.EndSlot())
    save.send("serve", {"visit": VISIT, "condition": "keeping_slack", "remedy": "renew"})
    seed(save, lambda s: None if s.slot is engine.Slot.NIGHT else engine.EndSlot())
    [work] = save.state()["night_work"]
    assert work["sticks_mark"] is True and work["mark_on"]["weekday"] == "saturday"
    before = save.state()["chalk"]["readings"][-1]["inches"]
    save.send("thread", {"visit": VISIT, "charms": ["tooth", "bit", "feather", "grass"]})
    [ring] = [r for r in save.state()["wall"] if r["ring"] == work["ring"]]
    assert ring["due"]["day"] == work["holds_till"]["day"], "the term shown before tying is the date the ring hangs for"
    while save.state()["weekday"] != "saturday":
        state = save.state()
        save.send("next" if state["counter"] is not None else "end_slot")
    assert save.state()["day"] == work["mark_on"]["day"], "the date named is the Saturday the mark is read"
    chalk = save.state()["chalk"]
    assert chalk["readings"][-1] == {"inches": before, "stuck": True} and chalk["weeks_stuck"] == 1
