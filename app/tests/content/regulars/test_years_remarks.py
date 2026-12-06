"""The regulars' remarks on the shopkeeper's looks as the years spent mount (design ruling on #717): Bryony from the first
keeping's years, Hob from the second's, Wilf from the third's, each riding on their first visit after and said once."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.services import shipped

from tests.content.customers.story_world import story_world

LIB = shipped()
WORLD = story_world(LIB)
SCENES = {"bryony_grey_hair": ("bryony", 22, 1), "hob_looks_old": ("hob", 215, 2), "wilf_gone_old": ("wilf", 54, 3)}
"""Scene: (the regular, a day one of their visits comes, the keepings that bring the years to its band)."""


def keepings(k: int) -> tuple[tuple[int, str], ...]:
    return tuple((d, "keeping") for d in range(1, k + 1))


def _at(scene: str, k: int, **changes: object) -> str | None:
    """The beat the regular's day brings once everything ahead of `scene` is behind the player, after `k` keepings."""
    day = SCENES[scene][1]
    state = replace(engine.new_game(1, WORLD), day=day, workings=keepings(k), **changes)
    beats = slot_beats(state, WORLD, day, engine.Slot.MORNING)
    return engine.counter(replace(state, beat=beats.index(scene)), WORLD) if scene in beats else None


def test_the_bands_start_at_the_years_each_keeping_brings_the_total_to() -> None:
    assert [(b, n) for b, n in engine.YEARS_BANDS] == [("none", 0), ("first", 3), ("second", 7), ("third", 12), ("plain", 18)]
    assert [engine.years_band(replace(engine.new_game(1, WORLD), workings=keepings(k))) for k in range(5)] == [
        "none", "first", "second", "third", "plain"]


@pytest.mark.parametrize("scene", SCENES)
def test_a_remark_comes_from_its_band_up_and_not_below(scene: str) -> None:
    first = SCENES[scene][2]
    assert [_at(scene, k) == scene for k in range(5)] == [k >= first for k in range(5)]


@pytest.mark.parametrize("scene", SCENES)
def test_a_remark_is_said_once(scene: str) -> None:
    assert _at(scene, 4, results=((scene, "seen"),)) != scene


def test_each_remark_rides_on_its_regulars_visit_and_no_one_else_s() -> None:
    riding = {r.scene: r.villager for r in LIB.content.days.riding}
    assert {s: riding[s] for s in SCENES} == {s: v for s, (v, _, _) in SCENES.items()}
    assert {s.id: s.cast for s in LIB.content.scenes if s.id in SCENES} == {s: (v,) for s, (v, _, _) in SCENES.items()}


def test_bryony_says_both_lines_in_one_scene_in_order() -> None:
    [scene] = [s for s in LIB.content.scenes if s.id == "bryony_grey_hair"]
    assert scene.lines == ("bryony_grey_hold_still", "bryony_grey_gran")


def test_a_line_keyed_on_a_band_reads_every_band_from_its_own_up() -> None:
    for scene, (_, _, first) in SCENES.items():
        [s] = [s for s in LIB.content.scenes if s.id == scene]
        assert s.when is not None
        [years] = [c for c in s.when.conditions if c.years is not None]
        assert years.states == tuple(b for b, _ in engine.YEARS_BANDS)[first:], scene
