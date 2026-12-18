"""The broker in the shipped content: at dusk on the ending day Wat brings the bottle, Ebba comes back to the back step
still kept, and Abner offers to hold the lamp while the keeping is let out; Kit's fate, Maud's fate and Abner's terms for
her whole release are read there. At dusk on Candlemas she crosses the doorstep and the queue at the back door has Mr Cobb
in it. Years against sleep decides whether she stays, in every version but the light one, where she stays and Mr Cobb is
turned away; memories, when heaviest, only adds its sign (design ruling on #258)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Next, Slot, State, apply, counter, preview_end_slot
from gotobeds_app.engine.content.model_days import Scene
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.sim.story.endings import check_ending
from tests.ending_contract.shipped_walk import cobb_unmet, differ_beyond, fixed, kit_fate, result_sets, seen, shipped_world, standing_in, walk

ENDING_DAY, CANDLEMAS = 284, 366
"""The ending day, Thursday 12 November; Tuesday 2 February."""
COLOURINGS = ["memories", "sleep", "years", "light"]


def _in(colouring: str = "light", results: tuple[tuple[str, str], ...] = (),
        terms: tuple[tuple[str, str], ...] = (), years: int = 0, slept: int = 0, hung: bool = True) -> State:
    """The walked save with The broker fixed, coloured so, with `years` keepings and `slept` mornings paid, and Kit's
    ring hung unless `hung` is False."""
    state = fixed("the_broker", "mix", colouring, None, results, terms, hung)
    return replace(state, workings=tuple((d, "keeping") for d in range(1, years + 1)), slept=tuple(range(2, 2 + slept)))


def _ours(state: State, day: int) -> list[str]:
    return [b for d, _, b in seen(state, day)[0] if d == day and b.startswith("broker_")]


def test_ebba_is_called_to_the_step_at_dusk_on_the_ending_day_and_the_skip_passes_to_candlemas():
    w, state = shipped_world(), _in()
    assert [(d, s) for d, s, b in seen(state, CANDLEMAS)[0] if b == "broker_calling"] == [(ENDING_DAY, Slot.AFTERNOON)]
    while counter(state, w) != "broker_calling_dusk":
        state = apply(state, EndSlot(), w)
    while counter(state, w) is not None:
        state = apply(state, Next(), w)
    preview = preview_end_slot(state, w)
    assert preview.skipped[0].day == ENDING_DAY + 1 and preview.arrives.day == CANDLEMAS


@pytest.mark.parametrize(("workings", "arrives"), [(0, True), (3, True), (8, False)])
def test_the_calling_brings_ebba_to_the_step_only_while_she_is_not_already_standing_there(workings: int, arrives: bool):
    """Where she has stood at the step for months the calling does not bring her (design ruling on #1089, item 5)."""
    state = replace(_in(), workings=tuple((d, "forgetting") for d in range(100, 100 + workings)))
    ours = _ours(state, ENDING_DAY)
    assert ("broker_ebba_step" in ours) is arrives
    assert ours[0] == "broker_calling_dusk" and "broker_calling" in ours


@pytest.mark.parametrize(("workings", "stands"), [(0, False), (3, False), (8, True)])
def test_where_she_already_stands_at_the_step_the_calling_finds_her_still_there(workings: int, stands: bool):
    state = replace(_in(), workings=tuple((d, "forgetting") for d in range(100, 100 + workings)))
    ours = _ours(state, ENDING_DAY)
    assert ("broker_ebba_still" in ours) is stands and ("broker_ebba_step" in ours) is not stands
    if stands:
        assert ours[:3] == ["broker_calling_dusk", "broker_ebba_still", "broker_calling"]


@pytest.mark.parametrize(("colouring", "years", "slept", "after"), [
    ("years", 6, 2, ["broker_stays"]),
    ("sleep", 2, 6, ["broker_goes"]),
    ("memories", 3, 2, ["broker_stays", "broker_memories_written"]),
    ("memories", 2, 3, ["broker_goes", "broker_memories_blank"]),
    ("memories", 2, 2, ["broker_stays", "broker_memories_written"]),
    ("light", 1, 3, ["broker_light"]),
])
def test_years_against_sleep_decides_whether_she_stays_and_memories_only_adds_its_sign(
        colouring: str, years: int, slept: int, after: list[str]):
    seen = _ours(_in(colouring, years=years, slept=slept), CANDLEMAS)
    closing = {"broker_goes": "broker_close_goes", "broker_light": "broker_close_stays_light_hang"}.get(after[0], "broker_close_stays_hang")
    assert seen == ["broker_candlemas", "broker_queue", "broker_cobb_left", *after, closing]


@pytest.mark.parametrize("bottle", ["cobb_doorstep_made", "cobb_doorstep_linnet", "left"])
def test_the_queue_tells_what_became_of_mrs_cobb_s_bottle_in_exactly_one_scene(bottle: str):
    names = {"cobb_doorstep_made": "broker_cobb_made", "cobb_doorstep_linnet": "broker_cobb_linnet", "left": "broker_cobb_left"}
    ours = [b for b in _ours(_in("years", (("cobb_bottle", bottle),), years=6, slept=2), CANDLEMAS) if b.startswith("broker_cobb_")]
    assert ours == [names[bottle]]


def test_the_ending_day_opens_on_the_calling_then_kit_then_maud():
    assert _ours(_in("years"), ENDING_DAY) == ["broker_calling_dusk", "broker_ebba_step", "broker_calling", "broker_kit_kept", "broker_maud_same"]


def test_kit_is_still_nine_where_wat_never_asked_after_his_cough():
    state = _in("years", results=(("wat_kit_cough", "unmet"),))
    assert _ours(state, ENDING_DAY) == ["broker_calling_dusk", "broker_ebba_step", "broker_calling", "broker_kit_kept", "broker_maud_same"]


def test_a_ring_that_gave_way_at_michaelmas_has_wat_say_so_in_place_of_kit_still_nine():
    assert _ours(_in("years", hung=False), ENDING_DAY) == ["broker_calling_dusk", "broker_ebba_step", "broker_calling", "broker_kit_gave", "broker_maud_same"]


@pytest.mark.parametrize("hung", [True, False])
def test_exactly_one_kit_fate_shows_for_every_result_his_visits_can_leave(hung: bool):
    w = shipped_world()
    fates = {f"broker_kit_{k}": k for k in ("grows", "saltcote", "easy_end", "kept", "gave")}
    for colouring in COLOURINGS:
        for results in result_sets("wat_kit_grow", "wat_kit_cough"):
            state = _in(colouring, results=tuple(results.items()), hung=hung)
            assert [fates[f] for f in fates if comes(state, w, f)] == [kit_fate(results, hung)], (colouring, results)


def _maud(results: dict[str, str]) -> str:
    """Maud's fate from her last three visits, worked out apart from the scenes' `when`s, as Something new reads it."""
    if results["abner_maud_changing"] == "maud_changing":
        return "changing"
    if results["abner_maud_water"] in ("abner_let_go", "abner_gate_goodbye"):
        return "water"
    if standing_in(results, "abner_maud_years") in ("maud_grey_hair", "maud_grey_warned"):
        return "grey"
    return "yesterday" if results["abner_maud_yesterday"] == "maud_yesterday" else "same"


def test_exactly_one_maud_fate_shows_for_every_result_her_visits_can_leave():
    w = shipped_world()
    fates = {f"broker_maud_{k}": k for k in ("changing", "grey", "same", "yesterday", "water")}
    for colouring in COLOURINGS:
        for results in result_sets("abner_maud_yesterday", "abner_maud_years", "abner_years_again", "abner_maud_changing", "abner_maud_water"):
            state = _in(colouring, results=tuple(results.items()))
            assert [fates[f] for f in fates if comes(state, w, f)] == [_maud(results)], (colouring, results)


@pytest.mark.parametrize(("term", "scene"), [("abner_sundew", "broker_terms_sundew"), ("abner_salt", "broker_terms_salt"),
                                             ("abner_nothing", "broker_terms_nothing")])
def test_what_you_asked_for_maud_s_whole_release_is_answered(term: str, scene: str):
    paid = _in("sleep", results=(("abner_maud_years", "maud_grey_hair"), ("abner_maud_changing", "maud_changing")),
               terms=(("abner_maud_changing", term),))
    assert _ours(paid, ENDING_DAY)[4:] == ["broker_maud_changing", scene]


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "the_broker" for c in s.when.conditions)}
    assert "broker_candlemas" in ours and not ours & {b for _, _, b in seen(walk(), CANDLEMAS)[0]}


def test_the_freeze_lets_the_candlemas_queue_write_the_first_meeting_with_mr_cobb():
    w, state = shipped_world(), _in("light")
    while counter(state, w) != "broker_queue":
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    state = cobb_unmet(state)
    after = apply(state, Next(), w)
    assert [x for x, _ in after.learned[len(state.learned):]] == ["cobb_inspector", "cobb_church_door"]
    assert check_ending(state, after, w) == []


COBBS = {f"broker_cobb_{k}": f"broker_cobb_{k}" for k in ("made", "linnet", "left")}


def _cobbs() -> list[Scene]:
    scenes = {s.id: s for s in shipped_world().content.scenes}
    return [scenes[i] for i in COBBS]


def test_the_three_cobb_scenes_of_the_queue_differ_only_in_their_line_and_the_bottle():
    assert differ_beyond(_cobbs(), COBBS, "cobb_bottle") == []


@pytest.mark.parametrize("drift", ["cast", "lines", "when"])
def test_a_cobb_scene_that_drifts_from_the_others_is_caught(drift: str):
    first, second, third = _cobbs()
    assert third.when is not None
    conditions = third.when.conditions
    third = {"cast": replace(third, cast=("cobb",)),
             "lines": replace(third, lines=(*third.lines, "broker_queue_cobb")),
             "when": replace(third, when=replace(conditions[0], states=conditions[0].states[:-1], also=conditions[1:]))}[drift]
    assert differ_beyond([first, second, third], COBBS, "cobb_bottle") == [third.id]
