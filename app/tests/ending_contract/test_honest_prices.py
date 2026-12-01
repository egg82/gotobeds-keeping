"""The Honest prices ending in the shipped content: at dusk on the ending day Wat brings the bottle and Ebba comes back to
the back step, still kept; the chapter skip passes to Christmas, where tea goes over the step, Wat's terms and the
colouring are read, the patron at the door comes by, and the last scene steps outside to sit beside her."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Next, Reached, Slot, State, apply, counter, preview_end_slot
from tests.ending_contract.shipped_walk import shipped_world, walk

ENDING_DAY, CHRISTMAS = 284, 327
"""The ending day, Thursday 12 November; Friday 25 December."""


def _in(colouring: str = "light", door: str = "abner", results: tuple[tuple[str, str], ...] = (),
        terms: tuple[tuple[str, str], ...] = ()) -> State:
    """The walked save with Honest prices fixed on it, coloured so, with `door` at the door."""
    state = walk()
    return replace(state, ending=Reached("honest_prices", "patron", colouring, door, ("bryony", "wat")),
                   results=(*state.results, *results), terms=(*state.terms, *terms))


def _seen(state: State, until: int = CHRISTMAS) -> list[tuple[int, Slot, str]]:
    """Every beat seen from `state` to the end of day `until`, with its day and slot."""
    w, seen = shipped_world(), list[tuple[int, Slot, str]]()
    while state.day <= until:
        beat = counter(state, w)
        if beat is not None:
            seen.append((state.day, state.slot, beat))
        state = apply(state, EndSlot() if beat is None else Next(), w)
    return seen


def _christmas(state: State) -> list[str]:
    return [b for d, _, b in _seen(state) if d == CHRISTMAS]


def test_ebba_comes_back_to_the_step_at_dusk_on_the_ending_day_and_the_skip_passes_to_christmas():
    w, state = shipped_world(), _in()
    assert [(d, s) for d, s, b in _seen(state) if b == "honest_calling"] == [(ENDING_DAY, Slot.AFTERNOON)]
    while counter(state, w) != "honest_calling":
        state = apply(state, EndSlot(), w)
    preview = preview_end_slot(apply(state, Next(), w), w)
    assert preview.skipped[0].day == ENDING_DAY + 1 and preview.arrives.day == CHRISTMAS


@pytest.mark.parametrize(("colouring", "scene"), [("memories", "honest_memories"), ("sleep", "honest_sleep"),
                                                  ("years", "honest_years")])
def test_christmas_dusk_is_coloured_by_what_was_spent_and_ends_on_the_step(colouring: str, scene: str):
    assert _christmas(_in(colouring)) == ["honest_dusk", "honest_parishes", scene, "honest_door_abner", "honest_step"]


def test_the_light_version_brings_kit_in_new_boots_only_if_he_was_let_grow():
    assert _christmas(_in())[2] == "honest_light_alone"
    assert _christmas(_in(results=(("wat_kit_grow", "kit_grows"),)))[2] == "honest_light_boots"


@pytest.mark.parametrize(("term", "scene"), [("wat_chestnuts", "honest_terms_chestnuts"),
                                             ("wat_spirits", "honest_terms_spirits"),
                                             ("wat_nothing", "honest_terms_nothing")])
def test_what_you_asked_of_wat_is_how_the_two_of_you_price_the_work(term: str, scene: str):
    paid = _in("years", results=(("wat_kit_renewal", "kit_kept"),), terms=(("wat_kit_renewal", term),))
    assert _christmas(paid)[2] == scene


@pytest.mark.parametrize("door", ["bryony", "abner", "lettice"])
def test_the_second_patron_comes_by_before_the_last_scene(door: str):
    assert _christmas(_in("sleep", door))[-2:] == [f"honest_door_{door}", "honest_step"]


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "honest_prices" for c in s.when.conditions)}
    assert "honest_step" in ours and not ours & {b for _, _, b in _seen(walk())}
