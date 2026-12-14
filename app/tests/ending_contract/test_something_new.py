"""The Something new ending in the shipped content: at dusk on the ending day Abner comes back from the third post with
the cord, Ebba walks in over the back step ageing again and is cross about the back room; Maud's fate is read in every
colouring, Abner's terms for her whole release are answered, then the colouring, the patron at the door and the night."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import over, close_scenes, EndSlot, Next, Reached, Slot, State, apply, counter
from gotobeds_app.engine.passing.beat_state import comes
from tests.ending_contract.shipped_walk import overriding, result_sets, shipped_world, standing_in, walk

ENDING_DAY = 284
"""Thursday 12 November."""
OPENING = ["new_carried", "new_walks_in", "new_walks_in_grey", "new_cross"]
CHANGING = ("abner_maud_years", "maud_grey_hair"), ("abner_maud_changing", "maud_changing")


def _in(colouring: str = "light", door: str = "wat", results: tuple[tuple[str, str], ...] = (),
        terms: tuple[tuple[str, str], ...] = ()) -> State:
    """The walked save with Something new fixed on it, coloured so, with `door` at the door."""
    state = walk()
    return replace(state, ending=Reached("something_new", "patron", colouring, door),
                   results=overriding(state, results), terms=(*state.terms, *terms))


def _seen(state: State) -> list[tuple[Slot, str]]:
    """Every beat seen from `state` to the end of the ending day, with its slot."""
    w, seen = shipped_world(), list[tuple[Slot, str]]()
    while state.day == ENDING_DAY and not over(state, w):
        beat = counter(state, w)
        if beat is not None and beat not in close_scenes(w.content):
            seen.append((state.slot, beat))
        state = apply(state, EndSlot() if beat is None else Next(), w)
    return seen


def _ours(state: State) -> list[str]:
    return [b for _, b in _seen(state) if b.startswith("new_")]


def test_ebba_walks_in_at_dusk_on_the_ending_day():
    seen = _seen(_in())
    assert [(s, b) for s, b in seen if b in OPENING] == [(Slot.AFTERNOON, b) for b in OPENING]


def _worked(workings: int) -> tuple[tuple[int, str], ...]:
    """Forgettings, which cost no years, bringing Ebba as near as `workings` of them do (`WORKINGS_TO_POST`)."""
    return tuple((d, "forgetting") for d in range(100, 100 + workings))


@pytest.mark.parametrize(("workings", "carried"), [(0, True), (3, True), (8, False)])
def test_abner_carries_the_cord_out_and_finds_her_gone_only_while_ebba_is_out_on_the_causeway(workings: int, carried: bool):
    """Where she has stood at the back step for months there is no post to carry it past (design ruling on #1089, item 5)."""
    ours = _ours(replace(_in(), workings=_worked(workings)))
    assert ("new_carried" in ours) is carried
    assert ours[:4] == (OPENING if carried else ["new_walks_in", "new_cross", "new_maud_same", "new_light"])


@pytest.mark.parametrize(("workings", "grey"), [(0, True), (3, True), (8, False)])
def test_the_grey_she_walks_in_with_is_told_only_while_she_has_come_in_off_the_causeway(workings: int, grey: bool):
    """Walking in over the step is told either way; the grey and the cough she carries in from out there are not."""
    ours = _ours(replace(_in(), workings=_worked(workings)))
    assert "new_walks_in" in ours and ("new_walks_in_grey" in ours) is grey


@pytest.mark.parametrize(("colouring", "scene", "night"), [("memories", "new_memories", "new_night"),
                                                         ("years", "new_years", "new_night"),
                                                         ("light", "new_light", "new_night")])
def test_the_colouring_comes_before_the_door_and_she_sleeps_that_night(colouring: str, scene: str, night: str):
    assert _ours(_in(colouring)) == [*OPENING, "new_maud_same", scene, "new_door_wat", night, "new_close"]


def test_in_the_sleep_version_she_sits_up_with_you_instead():
    assert _ours(_in("sleep"))[-3:] == ["new_door_wat", "new_sleep", "new_close"]


@pytest.mark.parametrize(("results", "scene"), [
    (CHANGING, "new_maud_changing"),
    ((("abner_maud_years", "maud_grey_hair"), ("abner_maud_changing", "declined")), "new_maud_grey"),
    ((("abner_maud_years", "maud_grey_hair"), ("abner_maud_changing", "none")), "new_maud_grey"),
    ((("abner_maud_water", "abner_let_go"),), "new_maud_water"),
    ((("abner_maud_water", "declined"),), "new_maud_same"),
    ((("abner_maud_water", "unmet"),), "new_maud_same"),
])
@pytest.mark.parametrize("colouring", ["memories", "sleep", "years", "light"])
def test_maud_s_fate_is_told_in_every_colouring(results: tuple[tuple[str, str], ...], scene: str, colouring: str):
    maud = [b for b in _ours(_in(colouring, results=results)) if b.startswith("new_maud_")]
    assert maud == [scene]


def _maud_results() -> list[dict[str, str]]:
    """Every set of results Maud's last three visits can leave, a visit whose `when` fails standing `"unmet"`."""
    return result_sets("abner_maud_years", "abner_years_again", "abner_maud_changing", "abner_maud_water")


def _fate(results: dict[str, str]) -> str:
    """The fate scene the fiction gives `results`, worked out apart from the scenes' own `when`s."""
    if results["abner_maud_changing"] == "maud_changing":
        return "new_maud_changing"
    if results["abner_maud_water"] in ("abner_let_go", "abner_gate_goodbye"):
        return "new_maud_water"
    grey = standing_in(results, "abner_maud_years") in ("maud_grey_hair", "maud_grey_warned")
    return "new_maud_grey" if grey else "new_maud_same"


def test_exactly_one_maud_fate_shows_for_every_result_her_visits_can_leave():
    w = shipped_world()
    fates = [s.id for s in w.content.scenes if s.id.startswith("new_maud_")]
    combos = _maud_results()
    assert len(fates) == 4 and {_fate(c) for c in combos} == set(fates)
    for results in combos:
        state = _in("years", results=tuple(results.items()))
        assert [f for f in fates if comes(state, w, f)] == [_fate(results)], results


@pytest.mark.parametrize(("term", "scene"), [("abner_sundew", "new_terms_sundew"), ("abner_salt", "new_terms_salt"),
                                             ("abner_nothing", "new_terms_nothing")])
def test_what_you_asked_for_maud_s_whole_release_is_answered(term: str, scene: str):
    paid = _in("years", results=CHANGING, terms=(("abner_maud_changing", term),))
    assert _ours(paid)[4:6] == ["new_maud_changing", scene]


def test_terms_from_an_earlier_job_are_not_answered_here():
    earlier = _in("years", results=(("abner_maud_sleep", "maud_sleeps"),), terms=(("abner_maud_sleep", "abner_salt"),))
    assert not any(b.startswith("new_terms_") for b in _ours(earlier))


@pytest.mark.parametrize("door", ["bryony", "wat", "lettice"])
def test_the_second_patron_comes_by_before_the_night(door: str):
    assert _ours(_in("memories", door))[-3:] == [f"new_door_{door}", "new_night", "new_close"]


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "something_new" for c in s.when.conditions)}
    assert "new_walks_in" in ours and not ours & {b for _, b in _seen(walk())}
