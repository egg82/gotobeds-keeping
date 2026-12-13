"""Lines as shipped that read what the save did (#1095, #1096, #1099): Maud's ankles and the angelica echo on whether
the dropsy was given angelica, Kit's burial on whether Amos's bell was called, and Agnes's two aching-legs visits as one
case family, so the second says a return's lines."""
from dataclasses import replace

import pytest

from gotobeds_app.content.when_checks import beat_states
from gotobeds_app.engine import State, holds, new_game, request_lines
from gotobeds_app.engine.counter.said import note_said
from gotobeds_app.services import shipped

LIB = shipped()
W = LIB.world()


def _at(day: int, *results: tuple[str, str]) -> State:
    return replace(new_game(1, W), day=day, results=results)


UNREACHED = {"abner_maud_dropsy": {"open", "owed"}, "amos_bell": {"owed"}}
"""States that cannot stand on the echo's day (`tests/branch_contract/held_out/test_late_unreachable.py`), which the
echoes there name in neither scene."""


def _states(beat: str) -> list[str]:
    return sorted(beat_states(LIB.content, LIB.threadings, LIB.unthreadings, beat, LIB.callings, LIB.forgettings))


def _reached(beat: str) -> list[str]:
    return [s for s in _states(beat) if s not in UNREACHED[beat]]


def _scenes_holding(state: State, *ids: str) -> list[str]:
    by_id = {s.id: s for s in W.content.scenes}
    return [x for x in ids if holds(state, W, by_id[x].when)]


@pytest.mark.parametrize("dropsy", _states("abner_maud_dropsy"))
def test_maud_s_ankles_are_better_by_the_angelica_only_when_she_had_it(dropsy: str) -> None:
    said = request_lines(_at(275, ("abner_maud_dropsy", dropsy)), W, W.content.visit_by_id["abner_maud_changing"])
    shown = [x for x in said if x.startswith("abner_ankles_down")]
    assert shown == ["abner_ankles_down" if dropsy == "abner_angelica" else "abner_ankles_down_untreated"]


@pytest.mark.parametrize("dropsy", _reached("abner_maud_dropsy"))
def test_the_angelica_echo_says_back_on_it_only_after_the_dropsy_had_it(dropsy: str) -> None:
    state = _at(275, ("abner_maud_dropsy", dropsy), ("abner_maud_changing", "abner_more_angelica"))
    held = _scenes_holding(state, "echo_abner_more_angelica", "echo_abner_more_angelica_again")
    assert held == ["echo_abner_more_angelica_again" if dropsy == "abner_angelica" else "echo_abner_more_angelica"]


@pytest.mark.parametrize("bell", _reached("amos_bell"))
def test_kit_s_burial_has_the_church_bell_only_when_it_was_called(bell: str) -> None:
    state = _at(261, ("wat_kit_cough", "wat_easy_end"), ("amos_bell", bell))
    held = _scenes_holding(state, "echo_kit_easy_end", "echo_kit_easy_end_bell")
    assert held == ["echo_kit_easy_end_bell" if bell == "bell_called" else "echo_kit_easy_end"]


@pytest.mark.parametrize(("beat", "day", "scenes"), [
    ("abner_maud_dropsy", 275, ("echo_abner_more_angelica", "echo_abner_more_angelica_again")),
    ("amos_bell", 261, ("echo_kit_easy_end", "echo_kit_easy_end_bell"))])
def test_a_state_that_cannot_stand_on_the_echo_s_day_brings_neither_echo(beat: str, day: int, scenes: tuple[str, str]) -> None:
    for unreached in UNREACHED[beat]:
        state = _at(day, ("wat_kit_cough", "wat_easy_end"), ("abner_maud_changing", "abner_more_angelica"), (beat, unreached))
        assert _scenes_holding(state, *scenes) == []


def test_agnes_s_harvest_legs_are_a_return_once_her_green_legs_came() -> None:
    harvest = W.content.visit_by_id["agnes_ache_stiff_harvest"]
    first = request_lines(_at(194), W, harvest)
    came = note_said(_at(194), f"family:{harvest.request[0]}", "agnes_ache_stiff_green")
    back = request_lines(came, W, harvest)
    assert first[:2] == ("agnes_ache_stiff_ask", "agnes_ache_stiff_harvest_signs")
    assert back[:2] == ("agnes_ache_stiff_again", "agnes_ache_stiff_again_signs")
    assert W.content.visit_by_id["agnes_ache_stiff_green"].request[0] == harvest.request[0]
