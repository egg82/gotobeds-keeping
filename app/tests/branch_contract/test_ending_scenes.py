"""The ending scenes' check (`sim/scenes/endings.py`) goes red on a scene waiting on an ending that no route on file
brings, stays quiet on one a route brings, and judges only the held lines of the beats it checked."""

import json
from dataclasses import replace
from functools import partial
from pathlib import Path

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Days, Slot, When
from gotobeds_app.sim import play
from gotobeds_app.sim.scenes import check_ending_scenes, endings
from gotobeds_app.sim.scenes.endings import ending_beats
from gotobeds_app.sim.violation import BRANCH_REACHABLE
from tests.sim_contract.lib import library

UNREACHED = "planted_shop_light"
"""The shop coloured light, which no run can bring: the shop is coloured by its customers, never by a cost."""
REACHED = "planted_shop_any"


@pytest.fixture(autouse=True)
def unchecked(monkeypatch: pytest.MonkeyPatch) -> None:
    """The branches' runs are read here, not their invariants, which the nightly job checks."""
    monkeypatch.setattr(endings, "play", partial(play, checked=False))


def _planted() -> Library:
    """The shipped content with two scenes on the shop's last morning, day 284: one waiting on it coloured light, one on
    any colouring of it."""
    lib, content = library(), library().content
    like = next(s for s in content.scenes if s.id == "shop_many")
    light = replace(like, id=UNREACHED, when=When(None, ("light",), ending="the_shop"))
    every = replace(like, id=REACHED, when=When(None, ("few", "some", "many"), ending="the_shop"))
    days = tuple(replace(d, beats={**d.beats, Slot.MORNING: (*d.beats[Slot.MORNING], light.id, every.id)})
                 if d.day == 284 else d for d in content.days.played)
    return replace(lib, content=replace(content, scenes=(*content.scenes, light, every), days=Days(days, content.days.unplaced)))


def _held(tmp_path: Path, held: dict[str, int]) -> Path:
    path = tmp_path / "held.json"
    path.write_text(json.dumps({"held": [{"beat": b, "issue": n} for b, n in held.items()]}))
    return path


def test_an_ending_scene_no_route_brings_goes_red(tmp_path: Path):
    found = check_ending_scenes(_planted(), only=frozenset({UNREACHED}), held_file=_held(tmp_path, {}))
    assert [(b.beat, b.state, b.came) for b in found.branches] == [(UNREACHED, "the_shop", False)]
    assert [(f.violation.invariant, f.violation.detail) for f in found.failures] == [
        (BRANCH_REACHABLE, f"{UNREACHED} did not come with its ending the_shop")]


def test_an_ending_scene_a_route_brings_comes(tmp_path: Path):
    held = _held(tmp_path, {REACHED: 1, "shop_few": 2})
    found = check_ending_scenes(_planted(), only=frozenset({REACHED}), held_file=held)
    assert [(b.beat, b.came) for b in found.branches] == [(REACHED, True)]
    assert [f.violation.detail for f in found.failures] == [f"{REACHED} is held under #1 and came"]


def test_every_scene_waiting_on_an_ending_is_searched():
    world = library().world()
    on_ending = {s.id for s in world.content.scenes if s.when is not None and any(c.on_ending for c in s.when.conditions)}
    beats = {b for b, _, _ in ending_beats(world)}
    assert beats and beats <= on_ending
    held = json.loads(endings.HELD_FILE.read_text())["held"]
    assert {h["beat"] for h in held} <= beats
