"""A showing's line that says what was given is a violation when nothing was given at the case it speaks of."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.sim.showings import unfilled
from gotobeds_app.sim.violation import UNFILLED
from tests.content.i6c.test_nan_lines import served

WORLD = shipped().world()
SCENE = ("nan_first_case_right", ("nan_first_case_right",))


def test_a_scene_naming_what_was_given_is_clear_once_the_visit_it_follows_is_served() -> None:
    assert unfilled(served(True), WORLD, *SCENE) == []


def test_it_is_a_violation_when_the_visit_was_never_served() -> None:
    found = unfilled(engine.new_game(1, WORLD), WORLD, *SCENE)
    assert [v.invariant for v in found] == [UNFILLED]


def test_a_news_line_is_a_violation_when_the_villager_has_no_first_case_to_name() -> None:
    state = replace(served(True), first_cases=())
    assert unfilled(state, WORLD, "nan_cough_chesty", ("nan_first_case_right",)) != []
