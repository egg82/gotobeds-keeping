"""A scene whose cast comes for a counter remedy (`collects`) takes one from stock as it is seen; with none held it takes
nothing and still goes. Nan's day-33 visits come for her linctus (#1100)."""
import pytest

from gotobeds_app.engine import Next, World, apply, content_from_data, new_game
from gotobeds_app.services import shipped

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s


def _world(tea: int) -> World:
    d = s.content_data(((1, b.day_of(["s_one"])),), tea=tea)
    next(x for x in d["scenes"] if x["id"] == "s_one")["collects"] = "tea"
    return World(b.calendar(), content_from_data(d), b.cases())


@pytest.mark.xfail(strict=True, reason="#1100: a scene never takes what its cast came for")
def test_a_scene_that_collects_takes_one_from_stock() -> None:
    w = _world(tea=2)
    after = apply(b.to_counter(new_game(1, w), w, "s_one"), Next(), w)
    assert after.held("tea") == 1 and after.results[-1] == ("s_one", "seen")


@pytest.mark.xfail(strict=True, reason="#1100: a scene never takes what its cast came for")
def test_a_scene_that_collects_with_none_held_takes_nothing_and_goes() -> None:
    w = _world(tea=0)
    after = apply(b.to_counter(new_game(1, w), w, "s_one"), Next(), w)
    assert after.held("tea") == 0 and after.results[-1] == ("s_one", "seen")


@pytest.mark.xfail(strict=True, reason="#1100: Nan comes for her linctus and leaves it on the shelf")
def test_nans_day_33_visits_collect_her_linctus() -> None:
    scenes = shipped().world().content.scene_by_id
    assert [scenes[x].collects for x in ("nan_back_step_knees", "nan_in_sitting")] == ["linctus", "linctus"]
