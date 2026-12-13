"""The ending scenes' check (`sim/scenes/endings.py`) goes red on a scene waiting on an ending that no route on file
brings, stays quiet on one a route brings, and judges only the held lines of the beats it checked. A sharded sweep steers each scene in one shard, and leaves a held
line naming no scene to the combine step (`absent`). A beat a scene waits
on unmet is not steered to come, The shop's middle colouring has a candidate that stops taking work in its band, and a
scene waiting on a recipe made has a candidate that makes it."""

import json
import random
from collections.abc import Callable
from dataclasses import replace
from functools import cache
from pathlib import Path

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Days, Decline, Make, Slot, When, new_game, when_of
from gotobeds_app.engine.endings.colour import SHOP_BANDS
from gotobeds_app.sim import play
from gotobeds_app.sim.run import Failure, Run
from gotobeds_app.sim.scenes import check_ending_scenes, endings
from gotobeds_app.sim.branches.check import aims
from gotobeds_app.sim.scenes.endings import candidates, ending_beats
from gotobeds_app.sim.scenes.leanings import candidate_player
from gotobeds_app.sim.sweep.shard import Shard, use
from gotobeds_app.sim.violation import BRANCH_REACHABLE
from tests.sim_contract.lib import library

UNREACHED = "planted_shop_light"
"""The shop coloured light, which no run can bring: the shop is coloured by its customers, never by a cost."""
REACHED = "planted_shop_any"


@cache
def _stood() -> Run:
    return play(library(), 1, "diligent", 2, checked=False)


def stood_run(came: str | None) -> Run:
    """A run cut short on day 2 that reads as having brought `came`, or nothing: the search's judging is read here, and the
    whole-route playing it stands in for is the nightly `--endings` job's (a run to day 285 is ~0.6 s, played twice)."""
    run = _stood()
    return run if came is None else replace(run, state=replace(run.state, results=(*run.state.results, (came, "came"))))


def route_brings(monkeypatch: pytest.MonkeyPatch, brings: frozenset[str]) -> None:
    """Every candidate's run of a beat in `brings` brings it; every other beat's runs bring nothing."""
    def played(lib: Library, seed: int, name: str, day: int, **_: object) -> Run:
        beat = name.removeprefix("ending:").split(":")[0]
        return stood_run(beat if beat in brings else None)
    monkeypatch.setattr(endings, "play", played)


@pytest.fixture(autouse=True)
def unchecked(monkeypatch: pytest.MonkeyPatch) -> None:
    """The routes' runs are stood in for here; a test that wants one brought says so with `route_brings`."""
    route_brings(monkeypatch, frozenset())


def planted() -> Library:
    """The shipped content with two scenes on the shop's last morning, day 284: one waiting on it coloured light, one on
    any colouring of it."""
    lib, content = library(), library().content
    like = next(s for s in content.scenes if s.id == "shop_many")
    light = replace(like, id=UNREACHED, when=When(None, ("light",), ending="the_shop"))
    every = replace(like, id=REACHED, when=When(None, ("few", "some", "many"), ending="the_shop"))
    days = tuple(replace(d, beats={**d.beats, Slot.MORNING: (*d.beats[Slot.MORNING], light.id, every.id)})
                 if d.day == 284 else d for d in content.days.played)
    return replace(lib, content=replace(content, scenes=(*content.scenes, light, every), days=Days(days, content.days.unplaced)))


def held_list(tmp_path: Path, held: dict[str, int]) -> Path:
    path = tmp_path / "held.json"
    path.write_text(json.dumps({"held": [{"beat": b, "issue": n} for b, n in held.items()]}))
    return path


def test_an_ending_scene_no_route_brings_goes_red(tmp_path: Path):
    found = check_ending_scenes(planted(), only=frozenset({UNREACHED}), held_file=held_list(tmp_path, {}))
    assert [(b.beat, b.state, b.came) for b in found.branches] == [(UNREACHED, "the_shop", False)]
    assert [(f.violation.invariant, f.violation.detail) for f in found.failures] == [
        (BRANCH_REACHABLE, f"{UNREACHED} did not come with its ending the_shop")]


def test_an_ending_scene_a_route_brings_comes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    route_brings(monkeypatch, frozenset({REACHED}))
    held = held_list(tmp_path, {REACHED: 1, "shop_few": 2})
    found = check_ending_scenes(planted(), only=frozenset({REACHED}), held_file=held)
    assert [(b.beat, b.came) for b in found.branches] == [(REACHED, True)]
    assert [f.violation.detail for f in found.failures] == [f"{REACHED} is held under #1 and came"]


def test_every_scene_waiting_on_an_ending_is_searched():
    world = library().world()
    on_ending = {s.id for s in world.content.scenes if s.when is not None and any(c.on_ending for c in s.when.conditions)}
    beats = {b for b, _, _ in ending_beats(world)}
    assert beats and beats <= on_ending
    held = json.loads(endings.HELD_FILE.read_text())["held"]
    assert {h["beat"] for h in held} <= beats


def test_a_beat_aimed_unmet_is_not_steered_to_come():
    world = library().world()
    when = when_of(world, "lettice_cups_again")
    assert when is not None
    waits = {c.beat for c in when.conditions if c.beat is not None}
    assert waits and not [a for a in aims(world, "lettice_cups_again", "unmet") if a[0] in waits]


def test_some_customers_has_a_candidate_that_declines_work_once_its_band_is_kept():
    lib = library()
    world = lib.world()
    _, day, when = next(t for t in ending_beats(world) if t[0] == "shop_some")
    start = new_game(1, world)
    kept = replace(start, results=(*start.results, *(("bryony_tom_cough", "bryony_told"),) * SHOP_BANDS[0]))
    asked = [candidate_player(world, c)(kept, lib, world, random.Random(1)) for c in candidates(lib, "shop_some", day, when)]
    assert Decline("bryony_gran_tired") in asked


@pytest.mark.xfail(strict=True, reason="#1105: no ending-scene candidate makes a recipe the scene waits on made")
def test_a_scene_waiting_on_a_recipe_made_has_a_candidate_that_makes_it():
    lib = library()
    world = lib.world()
    _, day, when = next(t for t in ending_beats(world) if t[0] == "shop_new_label")
    met = len(next(d for d in world.content.days.played if d.day == 9).beats[Slot.AFTERNOON])
    stocked = replace(new_game(1, world), day=9, slot=Slot.AFTERNOON, beat=met, stock=(("honey", 1), ("sage", 1)))
    asked = [candidate_player(world, c)(stocked, lib, world, random.Random(1)) for c in candidates(lib, "shop_new_label", day, when)]
    assert Make("linctus") in asked


@pytest.fixture
def sharded():
    yield use
    use(Shard())


def test_each_scene_is_steered_in_one_shard_only(tmp_path: Path, sharded: Callable[[Shard], None]):
    played: list[str] = []
    for index in (0, 1):
        sharded(Shard(index, 2))
        played += [b.beat for b in check_ending_scenes(planted(), only=frozenset({REACHED}), held_file=held_list(tmp_path, {}), absent=[]).branches]
    assert played == [REACHED]


def test_a_held_line_naming_no_scene_goes_to_absent_not_to_the_leg(tmp_path: Path):
    absent: list[Failure] = []
    held = held_list(tmp_path, {UNREACHED: 5, "no_such_scene": 9})
    found = check_ending_scenes(planted(), only=frozenset({UNREACHED, "no_such_scene"}), held_file=held, absent=absent)
    assert not found.failures
    assert [f.violation.detail for f in absent] == ["no_such_scene is held under #9 and is not checked"]
