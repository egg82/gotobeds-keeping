"""The broker in the shipped content: at dusk on the ending day Wat brings the bottle, Ebba comes back to the back step
still kept, and Abner offers to hold the lamp while the keeping is let out; Kit's fate, Maud's fate and Abner's terms for
her whole release are read there. At dusk on Candlemas she crosses the doorstep, the queue at the back door has Mr Cobb in
it, and the colouring decides whether she stays."""
import pytest

from gotobeds_app.engine import EndSlot, Next, Slot, State, apply, counter, preview_end_slot
from gotobeds_app.engine.passing.beat_state import comes
from tests.ending_contract.shipped_walk import fixed, kit_fate, result_sets, seen, shipped_world, walk

ENDING_DAY, CANDLEMAS = 284, 366
"""The ending day, Thursday 12 November; Tuesday 2 February."""
COLOURINGS = ["memories", "sleep", "years", "light"]


def _in(colouring: str = "light", results: tuple[tuple[str, str], ...] = (),
        terms: tuple[tuple[str, str], ...] = ()) -> State:
    return fixed("the_broker", "mix", colouring, None, results, terms)


def _ours(state: State, day: int) -> list[str]:
    return [b for d, _, b in seen(state, day)[0] if d == day and b.startswith("broker_")]


def test_ebba_is_called_to_the_step_at_dusk_on_the_ending_day_and_the_skip_passes_to_candlemas():
    w, state = shipped_world(), _in()
    assert [(d, s) for d, s, b in seen(state, CANDLEMAS)[0] if b == "broker_calling"] == [(ENDING_DAY, Slot.AFTERNOON)]
    while counter(state, w) != "broker_calling":
        state = apply(state, EndSlot(), w)
    while counter(state, w) is not None:
        state = apply(state, Next(), w)
    preview = preview_end_slot(state, w)
    assert preview.skipped[0].day == ENDING_DAY + 1 and preview.arrives.day == CANDLEMAS


@pytest.mark.parametrize(("colouring", "scene"), [("memories", "broker_memories"), ("sleep", "broker_sleep"),
                                                  ("years", "broker_years"), ("light", "broker_light")])
def test_she_crosses_on_candlemas_and_the_colouring_comes_after_the_queue(colouring: str, scene: str):
    assert _ours(_in(colouring), CANDLEMAS) == ["broker_candlemas", "broker_queue", scene]


def test_the_ending_day_opens_on_the_calling_then_kit_then_maud():
    assert _ours(_in("years"), ENDING_DAY) == ["broker_calling", "broker_kit_kept", "broker_maud_same"]


def test_exactly_one_kit_fate_shows_for_every_result_his_visits_can_leave():
    w = shipped_world()
    fates = {f"broker_kit_{k}": k for k in ("grows", "saltcote", "easy_end", "kept")}
    for colouring in COLOURINGS:
        for results in result_sets("wat_kit_grow", "wat_kit_cough"):
            state = _in(colouring, results=tuple(results.items()))
            assert [fates[f] for f in fates if comes(state, w, f)] == [kit_fate(results)], (colouring, results)


def _maud(results: dict[str, str]) -> str:
    """Maud's fate from her last three visits, worked out apart from the scenes' `when`s, as Something new reads it."""
    if results["abner_maud_changing"] == "maud_changing":
        return "changing"
    if results["abner_maud_water"] == "abner_let_go":
        return "water"
    return "grey" if results["abner_maud_years"] == "maud_grey_hair" else "same"


def test_exactly_one_maud_fate_shows_for_every_result_her_visits_can_leave():
    w = shipped_world()
    fates = {f"broker_maud_{k}": k for k in ("changing", "grey", "same", "water")}
    for colouring in COLOURINGS:
        for results in result_sets("abner_maud_years", "abner_maud_changing", "abner_maud_water"):
            state = _in(colouring, results=tuple(results.items()))
            assert [fates[f] for f in fates if comes(state, w, f)] == [_maud(results)], (colouring, results)


@pytest.mark.parametrize(("term", "scene"), [("abner_sundew", "broker_terms_sundew"), ("abner_salt", "broker_terms_salt"),
                                             ("abner_nothing", "broker_terms_nothing")])
def test_what_you_asked_for_maud_s_whole_release_is_answered(term: str, scene: str):
    paid = _in("sleep", results=(("abner_maud_years", "maud_grey_hair"), ("abner_maud_changing", "maud_changing")),
               terms=(("abner_maud_changing", term),))
    assert _ours(paid, ENDING_DAY)[2:] == ["broker_maud_changing", scene]


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "the_broker" for c in s.when.conditions)}
    assert "broker_candlemas" in ours and not ours & {b for _, _, b in seen(walk(), CANDLEMAS)[0]}
