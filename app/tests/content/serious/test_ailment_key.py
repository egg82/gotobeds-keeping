"""The `ailment` key on a `pool` condition (docs/decisions/counter.md, "A serious case let down is echoed by its
ailment"): one with it reads only that villager's serious endings of that ailment, one without reads ordinary endings
only, and the content checks hold each to what it can reach."""
from dataclasses import replace
from functools import cache

import pytest

from gotobeds_app import engine
from gotobeds_app.content.customers.echoes import check_echoes
from gotobeds_app.content.customers.serious import check_serious
from gotobeds_app.engine import When
from gotobeds_app.engine.content.kinds.when_data import when_from_data
from gotobeds_app.engine.counter.lapsing.pool_echo import QUIET, pool_scenes, pool_state, window
from gotobeds_app.engine.fields import Fault
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped

FESTERED, CHAPPED = "hob_hands_festered", "hob_hands_chapped"
SERIOUS = When(None, ("left", "missed"), pool="hob", ailment="festered")


@cache
def _world() -> engine.World:
    """The shipped world without its serious echoes: the readings below plant their own."""
    world = shipped().world()
    kept = tuple(s for s in world.content.scenes if s.when is None
                 or not any(c.ailment is not None or c.states == ("harmed",) for c in s.when.conditions))
    return replace(world, content=replace(world.content, scenes=kept))


def _due(*let_down: tuple[str, str, int], echoes: tuple[tuple[str, int], ...] = (), at: int = 0) -> engine.State:
    """A state on the first day (or day `at` of) the window of an ending from day 1, holding `let_down`."""
    world = _world()
    assert world.content.customers is not None and world.content.customers.echoes is not None
    days = window(world, 1, world.content.customers.echoes, CHAPPED)
    return replace(engine.new_game(6, world), day=days[at], let_down=let_down, pool_echoes=echoes)


def test_a_later_serious_ending_does_not_shadow_an_ordinary_one() -> None:
    state = _due((CHAPPED, "left", 1), (FESTERED, "missed", 1))
    assert pool_state(state, _world(), "hob") == "left"
    assert pool_state(state, _planted(), "hob", "festered") == "missed"


def test_a_serious_reading_ignores_ordinary_endings_and_other_ailments() -> None:
    state = _due((CHAPPED, "left", 1))
    assert pool_state(state, _world(), "hob") == "left", "control: the ordinary ending is due"
    assert pool_state(state, _world(), "hob", "festered") == QUIET
    assert pool_state(_due((FESTERED, "left", 1)), _world(), "hob", "chest_fever") == QUIET


def test_an_ordinary_echo_shown_does_not_count_as_the_serious_one() -> None:
    assert "echo_hob_left_1" in pool_scenes(_world())
    state = _due((FESTERED, "left", 1), echoes=(("echo_hob_left_1", 4),), at=1)
    assert pool_state(state, _planted(), "hob", "festered") == "left"


@cache
def _planted() -> engine.World:
    world = _world()
    scene = next(s for s in world.content.scenes if s.id == "echo_hob_left_1")
    planted = replace(scene, id="echo_hob_festered", when=SERIOUS)
    return replace(world, content=replace(world.content, scenes=(*world.content.scenes, planted)))


def test_a_scene_keyed_on_an_ailment_is_a_pool_echo_that_holds_on_its_ailment_only() -> None:
    world = _planted()
    assert pool_scenes(world)["echo_hob_festered"] == ("hob", ("left", "missed"), "festered")
    assert pool_scenes(world)["echo_hob_left_1"][2] is None
    assert holds(_due((FESTERED, "missed", 1)), world, SERIOUS)
    assert not holds(_due((CHAPPED, "left", 1)), world, SERIOUS)


def test_an_ailment_rides_only_on_pool() -> None:
    parsed = when_from_data({"pool": "hob", "ailment": "festered", "is": ["left"]}, "when")
    assert (parsed.pool, parsed.ailment) == ("hob", "festered")
    assert when_from_data({"pool": "hob", "is": ["left"]}, "when").ailment is None
    with pytest.raises(Fault) as refused:
        when_from_data({"trust": "a", "ailment": "festered", "is": ["x"]}, "when")
    assert (refused.value.where, refused.value.reason) == ("when.ailment", "conflicting_fields")


def test_an_ailment_the_villager_has_no_serious_pool_visit_for_is_unknown() -> None:
    lib, world = shipped(), _planted()
    assert list(check_serious(world.content, lib.cases, lib.serious)) == [], "control: Hob has a festered pool visit"
    last = len(world.content.scenes) - 1
    scenes = (*world.content.scenes[:last], replace(world.content.scenes[last], when=replace(SERIOUS, ailment="dropsy")))
    found = list(check_serious(replace(world.content, scenes=scenes), lib.cases, lib.serious))
    assert [(p.where, p.reason) for p in found] == [(f"scenes[{last}].when.ailment", "unknown_id")]


def test_an_ailment_keyed_echo_does_not_stand_in_for_an_ordinary_one() -> None:
    world = _world()
    assert list(check_echoes(world.content)) == [], "control: every ordinary echo is there"
    keyed = tuple(replace(s, when=replace(s.when, ailment="festered")) if s.when is not None and s.id in _hob_left(world)
                  else s for s in world.content.scenes)
    found = list(check_echoes(replace(world.content, scenes=keyed)))
    assert [(p.reason, p.detail) for p in found] == [("no_echo", ("hob", "left"))]


def _hob_left(world: engine.World) -> set[str]:
    return {s for s, (who, results, _) in pool_scenes(world).items() if who == "hob" and "left" in results}
