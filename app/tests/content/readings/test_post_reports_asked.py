"""Bryony's reports of Ebba's post at the sixth, fifth and third post have her walk out past Ebba after she has asked
the shop to keep something; a Bryony who never asked is not tied, so she gives no such report (design ruling on #1089,
item 6: "Never asked, never owed")."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.services import shipped

from tests.content.customers.story_world import story_world

WORLD = story_world(shipped())
ASKED = (("cottage", "bryony"),)
DAY = 247


def _after(scene: str, workings: int, asked: tuple[tuple[str, str], ...]) -> str | None:
    """The beat the morning of `DAY` brings once everything ahead of `scene` is behind the player, with `workings` brought
    her to the post `scene` reports and Bryony's trust close."""
    state = replace(engine.new_game(1, WORLD), day=DAY, trust=(("bryony", 4),), asked=asked,
                    workings=tuple((d, "keeping") for d in range(200, 200 + workings)))
    beats = slot_beats(state, WORLD, DAY, engine.Slot.MORNING)
    return None if scene not in beats else engine.counter(replace(state, beat=beats.index(scene)), WORLD)


REPORTS = [("ebba_post_6", 1), ("ebba_post_5", 2), ("ebba_post_3", 5)]


@pytest.mark.parametrize(("scene", "workings"), REPORTS)
def test_the_report_comes_once_bryony_has_asked(scene: str, workings: int) -> None:
    assert _after(scene, workings, ASKED) == scene


@pytest.mark.parametrize(("scene", "workings"), REPORTS)
def test_the_report_is_silent_while_she_has_never_asked(scene: str, workings: int) -> None:
    assert _after(scene, workings, ()) != scene


@pytest.mark.parametrize("scene", ["ebba_post_4", "ebba_post_2", "ebba_post_1"])
def test_the_reports_that_do_not_walk_past_her_stay_ungated(scene: str) -> None:
    workings = {"ebba_post_4": 4, "ebba_post_2": 6, "ebba_post_1": 7}[scene]
    assert _after(scene, workings, ()) == scene
