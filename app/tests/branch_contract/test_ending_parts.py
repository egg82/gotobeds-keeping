"""A long scene's candidate search is cut into parts (`sim/scenes/parts.py`) that a sharded sweep's legs share: the parts
together are the scene's candidates once each, a part that brings nothing is no failure in its leg, and the scene fails in
the combine (`tools/check_sweep_summaries.py`) only when no part brought it."""

import json
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from check_sweep_summaries import Leg, problems

from gotobeds_app.content import Library
from gotobeds_app.engine import When, World
from gotobeds_app.sim.players import Player
from gotobeds_app.sim.run import Failure, Run
from gotobeds_app.sim.scenes import check_ending_scenes, endings
from gotobeds_app.sim.scenes.endings import candidates, ending_beats
from gotobeds_app.sim.scenes.parts import Part, load_split
from gotobeds_app.sim.sweep.shard import Shard, fresh, parts, recorded, use
from tests.branch_contract.test_ending_scenes import REACHED, held_list, planted
from tests.sim_contract.lib import library

COUNT = 3
SIX = 6


@pytest.fixture
def sharded():
    yield use
    use(Shard())
    fresh()


@pytest.fixture
def six_candidates(monkeypatch: pytest.MonkeyPatch) -> Callable[[set[int]], None]:
    """`REACHED` searched over six candidates, of which only those at the given positions bring it: each is played as the
    scene's one real candidate (it comes), or as the same player stopped on day 3 (it cannot)."""
    real_play, real_player = endings.play, endings.candidate_player
    lib = planted()
    beat, day, when = next(t for t in ending_beats(lib.world()) if t[0] == REACHED)
    first = next(iter(candidates(lib, beat, day, when)))

    def arm(brings: set[int]) -> None:
        def some(lib: Library, beat: str, day: int, when: When) -> Iterator[int]:
            return iter(range(SIX))

        def player(world: World, i: int) -> tuple[int, Player]:
            return i, real_player(world, first)

        def played(lib: Library, seed: int, name: str, day: int, using: tuple[int, Player], checked: bool = True) -> Run:
            return real_play(lib, seed, name, day if using[0] in brings else 3, using=using[1], checked=False)

        monkeypatch.setattr(endings, "candidates", some)
        monkeypatch.setattr(endings, "candidate_player", player)
        monkeypatch.setattr(endings, "play", played)
    return arm


def _legs(tmp_path: Path, beat: str, count: int = 2) -> list[Leg]:
    """Every leg of a `count`-way split playing `beat` in COUNT parts, as the summaries `--summary` would write them."""
    split = tmp_path / "split.json"
    split.write_text(json.dumps({"parts": {beat: COUNT}}))
    legs: list[Leg] = []
    for index in range(count):
        use(Shard(index, count))
        fresh()
        absent: list[Failure] = []
        found = check_ending_scenes(planted(), only=frozenset({beat}), held_file=held_list(tmp_path, {}), absent=absent, split_file=split)
        assert not found.failures and not absent
        groups, missed = parts()
        every, owned = recorded()
        legs.append(Leg(f"{index + 1}/{count}", every, owned, [], groups, missed))
    return legs


def test_the_parts_are_the_scenes_candidates_once_each():
    lib = library()
    beat, day, when = next(t for t in ending_beats(lib.world()) if t[0] == "shop_some")
    total = len(list(candidates(lib, beat, day, when)))
    for count in (1, 2, 3, 7):
        spans = [range(total)[Part(beat, day, when, i, count).span(total)] for i in range(count)]
        assert [c for s in spans for c in s] == list(range(total))


def test_the_legs_play_each_part_once_and_a_scene_a_part_brings_is_quiet(tmp_path: Path, sharded: Callable[[Shard], None],
                                                                        six_candidates: Callable[[set[int]], None]):
    six_candidates({3})
    legs = _legs(tmp_path, REACHED)
    assert sorted(u for leg in legs for u in leg.owned) == sorted(legs[0].runs)
    assert [r for r in legs[0].runs if REACHED in r] == [f"1:ending:{REACHED}:{i}/{COUNT}" for i in (1, 2, 3)]
    assert sorted(m for leg in legs for m in leg.missed) == [f"ending:{REACHED}:1/{COUNT}", f"ending:{REACHED}:3/{COUNT}"]
    assert problems(legs) == []


def test_a_miss_inside_the_one_part_that_brings_a_scene_fails_the_combine(tmp_path: Path, sharded: Callable[[Shard], None],
                                                                         six_candidates: Callable[[set[int]], None]):
    six_candidates(set())
    legs = _legs(tmp_path, REACHED)
    assert problems(legs) == [f"{REACHED} did not come with its ending the_shop"]



def test_every_scene_the_split_file_cuts_is_a_scene_with_candidates_for_each_part():
    lib = library()
    split = load_split()
    beats = {t[0]: t for t in ending_beats(lib.world())}
    assert split and set(split) <= set(beats)
    for beat, count in split.items():
        assert count >= 2 and len(list(candidates(lib, *beats[beat]))) >= count * 2
