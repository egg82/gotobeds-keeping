"""Chance: seeded shuffle bags, one source per save, named streams that never disturb each other."""
import dataclasses
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

from gotobeds_app.engine import EndSlot, State, Wait, draw
from tests.engine_contract.plain import apply, new_game

APP = Path(__file__).resolve().parents[2]
ITEMS = ["ada", "bram", "cora", "dov", "edda", "finn", "gwen", "hale"]


def sequence(seed: int, stream: str, items: list[str], count: int) -> list[str]:
    state = new_game(seed)
    out: list[str] = []
    for _ in range(count):
        item, state = draw(state, stream, items)
        out.append(item)
    return out


@pytest.mark.parametrize("size", [1, 2, 3, 5, 8])
@pytest.mark.parametrize("seed", [0, 1, 99, -3, 2026])
def test_each_block_holds_every_item_exactly_once(size: int, seed: int) -> None:
    items = ITEMS[:size]
    drawn = sequence(seed, "visitors", items, size * 6)
    for start in range(0, len(drawn), size):
        assert Counter(drawn[start : start + size]) == Counter(items)


def test_blocks_are_reshuffled_not_repeated() -> None:
    blocks = {tuple(sequence(s, "v", ITEMS, 8)) for s in range(12)}
    later = {tuple(sequence(s, "v", ITEMS, 40)[8 * k : 8 * k + 8]) for s in range(3) for k in range(1, 5)}
    assert len(blocks) > 8
    assert len(later) > 6


def test_the_bag_never_repeats_inside_a_block_even_across_a_boundary_pair() -> None:
    drawn = sequence(5, "v", ITEMS, 80)
    for start in range(0, 80, 8):
        assert len(set(drawn[start : start + 8])) == 8


def test_draws_are_deterministic_across_fresh_calls() -> None:
    assert sequence(7, "a", ITEMS, 30) == sequence(7, "a", ITEMS, 30)


def test_a_draw_does_not_touch_its_input_and_counts_one() -> None:
    state = new_game(3)
    snapshot = dataclasses.replace(state)
    _, after = draw(state, "a", ITEMS)
    assert state == snapshot
    assert (state.drawn("a"), after.drawn("a")) == (0, 1)
    assert after.drawn("b") == 0
    assert (after.seed, after.day, after.slot, after.hours_left, after.turn) == (
        state.seed, state.day, state.slot, state.hours_left, state.turn,
    )


def test_the_same_state_gives_the_same_draw() -> None:
    state = new_game(3)
    assert draw(state, "a", ITEMS) == draw(state, "a", ITEMS)


def test_streams_are_independent_of_each_other() -> None:
    alone = sequence(11, "a", ITEMS, 24)
    state = new_game(11)
    mixed: list[str] = []
    for i in range(24):
        item, state = draw(state, "a", ITEMS)
        mixed.append(item)
        for _ in range(i % 4):
            _, state = draw(state, "b", ITEMS)
    assert mixed == alone
    assert state.drawn("a") == 24


def test_different_streams_give_different_sequences() -> None:
    pairs = [(sequence(s, "a", ITEMS, 8), sequence(s, "b", ITEMS, 8)) for s in range(20)]
    assert sum(a != b for a, b in pairs) >= 18


def test_different_seeds_give_different_sequences() -> None:
    firsts = {tuple(sequence(s, "a", ITEMS, 8)) for s in range(30)}
    assert len(firsts) >= 25


def test_draws_survive_commands_and_reproduce_from_the_count() -> None:
    state = new_game(21)
    live: list[str] = []
    for i in range(30):
        item, state = draw(state, "talk", ITEMS)
        live.append(item)
        state = apply(state, EndSlot() if i % 2 else Wait(1))
        assert state.drawn("talk") == i + 1
    for k in (0, 5, 8, 17, 29):
        resumed = dataclasses.replace(new_game(21), draws=(("talk", k),))
        item, _ = draw(resumed, "talk", ITEMS)
        assert item == live[k]


def test_the_draw_is_an_item_of_the_given_sequence() -> None:
    for items in ([1, 2, 3], [(1, "a"), (2, "b")], ["only"]):
        item, _ = draw(new_game(1), "x", items)
        assert item in items


def test_no_items_is_a_value_error() -> None:
    with pytest.raises(ValueError):
        draw(new_game(1), "x", [])


SCRIPT = """
import json, sys
from gotobeds_app.engine import World, calendar_from_data, draw, new_game
items = ["ada", "bram", "cora", "dov", "edda", "finn", "gwen", "hale"]
out = {}
for stream in ("visitors", "talk", "ünï"):
    state = new_game(77, World(calendar_from_data({"first_day": "2026-02-02", "feasts": [], "events": [], "moon": {"source": "x", "phases": []}})))
    out[stream] = []
    for _ in range(32):
        item, state = draw(state, stream, items)
        out[stream].append(item)
json.dump(out, sys.stdout)
"""


def run_fresh(hashseed: str) -> dict[str, list[str]]:
    env = {**os.environ, "PYTHONHASHSEED": hashseed, "PYTHONPATH": str(APP)}
    done = subprocess.run([sys.executable, "-c", SCRIPT], env=env, cwd=APP, capture_output=True, text=True, check=True)
    result: dict[str, list[str]] = json.loads(done.stdout)
    return result


def test_draws_do_not_depend_on_the_hash_seed_or_the_process() -> None:
    one, two = run_fresh("1"), run_fresh("2")
    assert one == two
    assert one["visitors"] == sequence(77, "visitors", ITEMS, 32)
    assert one["ünï"] == sequence(77, "ünï", ITEMS, 32)


def test_state_is_a_value() -> None:
    state: State = new_game(1)
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(state, "day", 5)
