"""Nan's lines (#1097): on day 33 she says there was no linctus only when none was handed over, and on day 9 she answers
how her chest was treated before she asks for the linctus."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.minigames.diagnosis import Answer, winners
from gotobeds_app.services import shipped
from tests.content.i6c.walk import W, played, walk

NONE = "nan_no_linctus"
SCENES = {"nan_in_sitting": ("none", "nan_sits_first"), "nan_back_step_knees": ("gran_kept", "nan_knocks_back_door")}
"""Her day-33 scene: the Bryony's Gran result that brings it, and its first line."""


def _afternoon(scene: str, held: int, made: tuple[tuple[str, int], ...] = ()) -> list[str]:
    gran, _ = SCENES[scene]
    return played(33, (("bryony_keep_gran", gran),), engine.Slot.AFTERNOON,
                  held=(("linctus", held),) if held else (), made=made)


@pytest.mark.parametrize("scene", SCENES)
def test_with_no_linctus_to_hand_over_she_says_so_after_her_scene(scene: str) -> None:
    lines = _afternoon(scene, 0)
    assert SCENES[scene][1] in lines and lines.index(NONE) > lines.index(SCENES[scene][1])


@pytest.mark.parametrize("scene", SCENES)
def test_a_linctus_made_then_forgotten_is_still_handed_over_and_the_none_line_does_not_play(scene: str) -> None:
    assert _afternoon(scene, 1, made=()) and NONE not in _afternoon(scene, 1, made=())


@pytest.mark.parametrize("scene", SCENES)
def test_a_linctus_made_and_held_is_handed_over_and_the_none_line_does_not_play(scene: str) -> None:
    assert NONE not in _afternoon(scene, 1, made=(("linctus", 1),))


def test_at_the_back_step_she_asks_for_it_last_so_the_none_line_follows_the_asking() -> None:
    lines = _afternoon("nan_back_step_knees", 0)
    assert lines.index("nan_not_coming_in") == lines.index(NONE) - 1


def _served(right: bool) -> engine.State:
    visit = W.content.visit_by_id["nan_cough_chesty"]
    case = shipped().cases[visit.case or ""]
    won = winners(case)
    a = next(Answer(c, r) for c, rs in case.treats.items() for r in rs if (Answer(c, r) in won) == right)
    state = replace(engine.new_game(1, W), day=2, next_up=("nan_cough_chesty",))
    return engine.apply(state, engine.Serve("nan_cough_chesty", a.condition, a.remedy), W)


@pytest.mark.parametrize(("right", "line", "other"), [(True, "nan_first_case_right", "nan_first_case_wrong"),
                                                      (False, "nan_first_case_wrong", "nan_first_case_right")])
def test_on_day_nine_she_answers_how_her_chest_was_treated_just_before_she_asks_for_the_linctus(
        right: bool, line: str, other: str) -> None:
    state = replace(_served(right), day=9, slot=engine.Slot.AFTERNOON, hours_left=4, beat=0)
    lines = walk(state)
    assert line in lines and other not in lines and lines.index(line) < lines.index("nan_wants_linctus")


def test_nothing_is_said_of_a_chest_never_treated() -> None:
    lines = played(9, (), engine.Slot.AFTERNOON)
    assert "nan_wants_linctus" in lines and not {"nan_first_case_right", "nan_first_case_wrong"} & set(lines)


def test_the_two_first_case_scenes_are_keyed_on_every_reply_by_what_it_meets() -> None:
    replies = W.content.visit_by_id["nan_cough_chesty"].on_outcome
    expect = {"nan_first_case_right": {o for o, r in replies.items() if r.meets == "real_problem"},
              "nan_first_case_wrong": {o for o, r in replies.items() if r.meets != "real_problem"}}
    assert all(expect.values())
    for scene, outcomes in expect.items():
        when = W.content.scene_by_id[scene].when
        assert when is not None and [(c.beat, set(c.states)) for c in when.conditions] == [("nan_cough_chesty", outcomes)]
