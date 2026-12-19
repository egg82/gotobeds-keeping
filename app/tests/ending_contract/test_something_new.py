"""The Something new ending in the shipped content: at dusk on the ending day Abner comes back from the third post with
the cord, Ebba walks in over the back step ageing again and is cross about the back room; Maud's fate is read in every
colouring, Abner's terms for her whole release are answered, then the colouring, the patron at the door and the night."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import over, close_scenes, EndSlot, Next, Reached, Slot, State, When, apply, counter
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.content.when_checks import beat_states
from gotobeds_app.engine.marsh.hold import POST_BANDS
from gotobeds_app.services import shipped
from tests.ending_contract.shipped_walk import overriding, result_sets, shipped_world, standing_in, walk

ENDING_DAY = 284
"""Thursday 12 November."""
OPENING = ["new_carried_alone", "new_walks_in", "new_cross"]
LIB = shipped()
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


@pytest.mark.parametrize(("workings", "offer", "carried"), [(0, None, "new_carried_alone"), (3, "abner_carried", "new_carried"),
                                                         (3, "left", "new_carried_alone"), (8, None, "new_carried_step"),
                                                         (8, "left", "new_carried_step"),
                                                         (8, "abner_carried", "new_carried_step_abner")])
def test_abner_carries_the_cord_out_and_finds_her_gone_only_while_ebba_is_out_on_the_causeway(
        workings: int, offer: str | None, carried: str):
    """Where she has stood at the back step for months there is no post to carry it past (design ruling on #1089, item
    5): the cords went to her feet there, carried by Abner only if he was given the jar."""
    results = () if offer is None else (("abner_offer", offer),)
    ours = _ours(replace(_in(results=results), workings=_worked(workings)))
    assert [b for b in ours if b.startswith("new_carried")] == [carried]
    assert ours[:3] == [carried, "new_walks_in", "new_cross"]


def test_one_cord_scene_holds_for_every_post_and_every_answer_to_abner_s_offer():
    states = beat_states(LIB.content, LIB.threadings, LIB.unthreadings, "abner_offer", LIB.callings, LIB.forgettings)
    scenes = [LIB.content.scene_by_id[s] for s in ("new_carried", "new_carried_alone", "new_carried_step", "new_carried_step_abner")]
    for post in POST_BANDS:
        for state in states:
            holding = [s for s in scenes if s.when is not None and all(_names(c, post, state) for c in s.when.conditions)]
            coming = [s.id for s in holding if not {h.id for h in holding} & set(s.variants)]
            assert len(coming) == 1, (post, state, coming)


def test_one_nothing_for_the_carrying_line_holds_for_every_answer_to_abner_s_offer():
    reachable = beat_states(LIB.content, LIB.threadings, LIB.unthreadings, "abner_offer", LIB.callings, LIB.forgettings)
    assert {"abner_carried", "left", "unmet"} <= reachable
    states = ("abner_carried", "left", "unmet")
    scenes = [LIB.content.scene_by_id[s] for s in ("new_terms_nothing", "new_terms_nothing_alone")]
    for state in states:
        holding = [s for s in scenes if s.when is not None and all(_names(c, "far", state) for c in s.when.conditions)]
        coming = [s.id for s in holding if not {h.id for h in holding} & set(s.variants)]
        assert coming == ["new_terms_nothing" if state == "abner_carried" else "new_terms_nothing_alone"], (state, coming)


def _names(c: When, post: str, offer: str) -> bool:
    """Whether condition `c` holds at Ebba's `post` with Abner's offer standing `offer` (the ending holds)."""
    if c.beat == "abner_offer":
        return offer in c.states
    return post in c.states if c.hold == "post" else c.ending is not None or c.beat == "abner_maud_changing" or c.terms is not None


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
    ((("abner_maud_water", "declined"), ("abner_maud_yesterday", "maud_yesterday")), "new_maud_yesterday"),
    ((("abner_maud_water", "unmet"), ("abner_maud_yesterday", "maud_yesterday")), "new_maud_yesterday"),
])
@pytest.mark.parametrize("colouring", ["memories", "sleep", "years", "light"])
def test_maud_s_fate_is_told_in_every_colouring(results: tuple[tuple[str, str], ...], scene: str, colouring: str):
    maud = [b for b in _ours(_in(colouring, results=results)) if b.startswith("new_maud_")]
    assert maud == [scene]


def _maud_results() -> list[dict[str, str]]:
    """Every set of results Maud's last three visits can leave, a visit whose `when` fails standing `"unmet"`."""
    return result_sets("abner_maud_yesterday", "abner_maud_years", "abner_years_again", "abner_maud_changing", "abner_maud_water")


def _fate(results: dict[str, str]) -> str:
    """The fate scene the fiction gives `results`, worked out apart from the scenes' own `when`s."""
    if results["abner_maud_changing"] == "maud_changing":
        return "new_maud_changing"
    if results["abner_maud_water"] in ("abner_let_go", "abner_gate_goodbye"):
        return "new_maud_water"
    grey = standing_in(results, "abner_maud_years") in ("maud_grey_hair", "maud_grey_warned")
    if grey:
        return "new_maud_grey"
    return "new_maud_yesterday" if results["abner_maud_yesterday"] == "maud_yesterday" else "new_maud_same"


def test_exactly_one_maud_fate_shows_for_every_result_her_visits_can_leave():
    w = shipped_world()
    fates = [s.id for s in w.content.scenes if s.id.startswith("new_maud_")]
    combos = _maud_results()
    assert len(fates) == 5 and {_fate(c) for c in combos} == set(fates)
    for results in combos:
        state = _in("years", results=tuple(results.items()))
        assert [f for f in fates if comes(state, w, f)] == [_fate(results)], results


@pytest.mark.parametrize(("term", "scene"), [("abner_sundew", "new_terms_sundew"), ("abner_salt", "new_terms_salt"),
                                             ("abner_nothing", "new_terms_nothing_alone")])
def test_what_you_asked_for_maud_s_whole_release_is_answered(term: str, scene: str):
    paid = _in("years", results=CHANGING, terms=(("abner_maud_changing", term),))
    assert _ours(paid)[3:5] == ["new_maud_changing", scene]


@pytest.mark.parametrize(("offer", "back"), [("abner_carried", True), ("left", False), (None, False)])
def test_ebba_sets_the_jar_back_straight_after_she_is_cross_and_only_when_abner_took_it(offer: str | None, back: bool):
    ours = _ours(_in(results=() if offer is None else (("abner_offer", offer),)))
    assert ("new_jar_back" in ours) is back
    if back:
        assert ours[ours.index("new_cross") + 1] == "new_jar_back"


def test_nothing_for_the_carrying_is_said_only_to_a_man_who_carried():
    paid = _in("years", results=(*CHANGING, ("abner_offer", "abner_carried")), terms=(("abner_maud_changing", "abner_nothing"),))
    assert [b for b in _ours(paid) if b.startswith("new_terms_")] == ["new_terms_nothing"]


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
