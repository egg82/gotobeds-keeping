"""Snapshot contract: `state_to_wire` and `state_from_wire` carry any reachable state, exactly, as JSON; data of any other
shape is refused (engine/__init__.py docstrings)."""
import functools
import json
import os
from dataclasses import fields
from typing import Any

import pytest

from gotobeds_app import engine
from tests.engine_contract.gen import SEEDS, play_live, random_commands
from tests.nightly import ENV
from tests.snapshot_contract.runs import WALK_CASES, WALKS, filled, passed_beat_walk, reached, walk


def through_json(state: engine.State) -> engine.State:
    return engine.state_from_wire(json.loads(json.dumps(engine.state_to_wire(state))))


WALK_IDS = [f"{seed}-{player}-{day}" for seed, player, day in WALKS]


@pytest.mark.parametrize("spec", WALK_CASES, ids=WALK_IDS)
def test_every_state_of_a_walk_survives_json_and_comes_back_equal(spec: tuple[int, str, int]):
    w = walk(*spec)
    assert len(w.states) > 40
    for state in w.states:
        assert through_json(state) == state


@pytest.mark.nightly
def test_states_with_the_fields_no_walk_reaches_survive_too_and_the_walks_leave_only_those():
    w = walk(*WALKS[-1])
    by_hand = {"coming", "clues", "kept_label", "forgot_ebba", "wants_passed", "let_go", "stays_away"}
    assert "passed" in reached(passed_beat_walk())
    assert {f.name for f in fields(engine.State)} - reached(w) - reached(passed_beat_walk()) - {"seed", "draws"} == by_hand
    for state in w.states[::10]:
        assert through_json(filled(state)) == filled(state)
        assert by_hand <= {f.name for f in fields(state) if getattr(filled(state), f.name) != getattr(state, f.name)}


def test_a_walk_that_draws_from_the_bags_survives_too():
    w = walk(*WALKS[2])
    assert "draws" in reached(w)
    assert all(through_json(state) == state for state in w.states)


@pytest.mark.nightly
def test_a_walk_to_an_ending_survives_too():
    w = walk(*WALKS[-1])
    assert {"ending", "name", "gender"} <= reached(w)


def test_states_of_the_bare_world_survive_whatever_the_random_commands_do():
    for n, seed in enumerate(SEEDS):
        for state in play_live(seed, random_commands(n, 60)).states:
            assert through_json(state) == state


def test_the_wire_is_the_same_for_equal_states_and_differs_for_different_ones():
    states = walk(*WALKS[1]).states
    assert [engine.state_to_wire(s) for s in states] == [engine.state_to_wire(s) for s in states]
    for before, after in zip(states, states[1:]):
        assert before != after
        assert engine.state_to_wire(before) != engine.state_to_wire(after)


def test_the_wire_is_json_data_a_database_can_store():
    last = walk(*WALKS[1]).states[-1]
    wire = engine.state_to_wire(last)
    assert isinstance(wire, dict)
    assert json.loads(json.dumps(wire)) == wire
    assert json.dumps(wire) == json.dumps(engine.state_to_wire(through_json(last)))


@pytest.mark.parametrize("bad", [None, [], "state", 3, True, [("seed", 1)]])
def test_data_that_is_not_an_object_is_refused(bad: Any):
    with pytest.raises(ValueError):
        engine.state_from_wire(bad)


def paths(node: dict[Any, Any] | list[Any], here: tuple[Any, ...] = ()) -> list[tuple[Any, ...]]:
    """Every place in the wire: each key of each object and each item of each list."""
    found: list[tuple[Any, ...]] = []
    items: list[tuple[Any, Any]] = list(node.items()) if isinstance(node, dict) else list(enumerate(node))
    for key, child in items:
        found.append(here + (key,))
        if type(child) in (dict, list):
            found += paths(child, here + (key,))
    return found


def at(root: Any, path: tuple[Any, ...]) -> Any:
    for step in path:
        root = root[step]
    return root


def wrong_for(value: Any) -> list[Any]:
    """Values of another type than `value`, each one of the wire's own types."""
    if isinstance(value, bool):
        return ["x", 1, [1]]
    if isinstance(value, int):
        return ["x", True, [1]]
    if isinstance(value, str):
        return [7, [1]]
    if value is None:
        return [[1]]
    return ["x", 7]


@functools.cache
def rich_wire_text() -> str:
    """A late state's wire with the by-hand fields filled: the day-100 walk's in a pull request, the walk to an ending's nightly."""
    wire = engine.state_to_wire(filled(walk(*(WALKS[-1] if os.environ.get(ENV) else WALKS[1])).states[-1]))
    assert isinstance(wire, dict)
    return json.dumps(wire)


def rich_wire() -> dict[str, Any]:
    return json.loads(rich_wire_text())


def test_the_late_wire_has_enough_places_to_break_for_the_next_tests_to_mean_something():
    wire = rich_wire()
    assert len(paths(wire)) > 100
    assert any(len(p) > 2 for p in paths(wire))


def test_an_object_key_missing_anywhere_is_refused():
    wire = rich_wire()
    keyed = [p for p in paths(wire) if isinstance(p[-1], str)]
    assert keyed
    for path in keyed:
        broken = rich_wire()
        del at(broken, path[:-1])[path[-1]]
        with pytest.raises(ValueError):
            engine.state_from_wire(broken)


def test_an_object_key_added_anywhere_is_refused():
    wire = rich_wire()
    holders = [()] + [p for p in paths(wire) if isinstance(at(wire, p), dict)]
    for path in holders:
        broken = rich_wire()
        at(broken, path)["extra"] = 1
        with pytest.raises(ValueError):
            engine.state_from_wire(broken)


def sampled(wire: dict[str, Any]) -> list[tuple[Any, ...]]:
    """`paths(wire)` with each collection (a list of more than three items) sampled once per distinct place and type:
    a place is the path with the collection's index dropped, so a field only some items carry is its own place, and the
    value's type is part of the key, so an item where a field is null, or a span with `fills`, is kept beside one where
    it is text. Shorter lists are fixed-size tuples whose places differ, so every place of those stays."""
    seen: set[tuple[Any, ...]] = set()
    kept: list[tuple[Any, ...]] = []
    for path in paths(wire):
        place = tuple(0 if isinstance(step, int) and len(at(wire, path[:n])) > 3 else step for n, step in enumerate(path))
        key = (place, type(at(wire, path)).__name__)
        if key not in seen:
            seen.add(key)
            kept.append(path)
    return kept


def test_sampling_keeps_every_place_of_a_short_tuple_and_each_kind_of_item_in_a_collection():
    wire = {"pair": ["a", 1], "many": [["x", 2], ["y", 3], ["z", None], ["w", 5]],
            "spans": [{"text": "a"}, {"text": "b"}, {"text": "c", "fills": "due"}, {"text": "d"}]}
    assert sampled(wire) == [("pair",), ("pair", 0), ("pair", 1), ("many",), ("many", 0), ("many", 0, 0),
                             ("many", 0, 1), ("many", 2, 1), ("spans",), ("spans", 0), ("spans", 0, "text"),
                             ("spans", 2, "fills")]
    late = rich_wire()

    def shape(ps: list[tuple[Any, ...]]) -> set[tuple[Any, ...]]:
        return {(tuple("*" if isinstance(step, int) else step for step in p), type(at(late, p)).__name__) for p in ps}

    assert shape(sampled(late)) == shape(paths(late))


def test_a_value_of_the_wrong_type_anywhere_is_refused():
    wire = rich_wire()
    for path in sampled(wire):
        for bad in wrong_for(at(wire, path)):
            broken = rich_wire()
            at(broken, path[:-1])[path[-1]] = bad
            with pytest.raises(ValueError):
                engine.state_from_wire(broken)


@pytest.mark.parametrize("key", ["seed", "day", "slot", "hours_left", "turn"])
def test_a_field_every_state_has_cannot_be_null(key: str):
    broken = rich_wire()
    broken[key] = None
    with pytest.raises(ValueError):
        engine.state_from_wire(broken)


def test_a_state_read_back_is_an_independent_value():
    wire = rich_wire()
    state = engine.state_from_wire(wire)
    wire["day"] = 9999
    assert state.day != 9999
