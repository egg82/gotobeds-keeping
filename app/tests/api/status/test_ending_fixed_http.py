"""`ending_fixed` over HTTP: true from the moment an ending is fixed, through the closing and after play is over; false before."""
from collections.abc import Callable

from fastapi.testclient import TestClient

from gotobeds_app import engine
from tests.api.seeded import seed, world_of
from tests.api.test_make_http import Save

Maker = Callable[[int], TestClient]


def walk_on(save: Save, stop: Callable[[engine.State, engine.World], bool]) -> engine.State:
    world = world_of(save)
    return seed(save, lambda s: None if stop(s, world) else engine.EndSlot() if engine.counter(s, world) is None else engine.Next())


def test_the_state_says_an_ending_is_fixed_before_play_is_over_and_after(make_client: Maker):
    save = Save(make_client)
    save.send("serve", {"visit": "bryony_gran_tired", "condition": "bryony_sleepless", "remedy": "sleep_tea"})
    assert save.state()["ending_fixed"] is False
    fixed = walk_on(save, lambda s, w: engine.frozen(s))
    view = save.state()
    assert engine.frozen(fixed) and not engine.over(fixed, world_of(save))
    assert (view["ending_fixed"], view["end_card"]) == (True, None)
    assert view["wall"] and [(r["due"], r["gives_way"]) for r in view["wall"]] == [(None, None)] * len(view["wall"]), "a held ring says nothing of giving way"
    walk_on(save, lambda s, w: engine.over(s, w))
    view = save.state()
    assert (view["ending_fixed"], view["end_card"] is not None) == (True, True)
