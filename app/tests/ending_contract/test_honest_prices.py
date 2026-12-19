"""The Honest prices ending in the shipped content: at dusk on the ending day Wat brings the bottle and Ebba comes back to
the back step, still kept; the chapter skip passes to Christmas, where tea goes over the step, Wat's terms and the
colouring are read, Kit's fate is told in every version, the patron at the door comes by, and the last scene steps outside
to sit beside her. Because the back room serves three parishes in this ending, the Assessor comes to the back door
himself."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import close_scenes, over
from gotobeds_app.engine.content.model_days import Scene
from gotobeds_app.engine import EndSlot, Next, Reached, Slot, State, apply, counter, preview_end_slot
from gotobeds_app.engine.counter.order import slot_beats
from gotobeds_app.sim.story.endings import changed_after, check_ending
from tests.ending_contract.shipped_walk import cobb_unmet, differ_beyond, kit_ring, overriding, shipped_world, walk

KEPT = "honest_kit_kept"
"""The walked save lets Wat go unanswered at both of Kit's visits, so Kit is still kept while his ring is renewed."""
GAVE = "honest_kit_gave"
"""And when his ring gave way at Michaelmas, as the walk leaves it, his fate is this."""

DOORSTEP = "cobb_doorstep_left"
"""Mr Cobb's back-door scene on the walked save, which lets his bottle ask go."""
ENDING_DAY, CHRISTMAS = 284, 327
"""The ending day, Thursday 12 November; Friday 25 December."""


def _in(colouring: str = "light", door: str = "abner", results: tuple[tuple[str, str], ...] = (),
        terms: tuple[tuple[str, str], ...] = (), hung: bool = True) -> State:
    """The walked save with Honest prices fixed on it, coloured so, with `door` at the door, and Kit's ring hung unless
    `hung` is False."""
    state = kit_ring(walk(), hung)
    return replace(state, ending=Reached("honest_prices", "patron", colouring, door),
                   results=overriding(state, results), terms=(*state.terms, *terms))


def _seen(state: State, until: int = CHRISTMAS) -> list[tuple[int, Slot, str]]:
    """Every beat seen from `state` to the end of day `until`, with its day and slot."""
    w, seen = shipped_world(), list[tuple[int, Slot, str]]()
    while state.day <= until and not over(state, w):
        beat = counter(state, w)
        if beat is not None and beat not in close_scenes(w.content):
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
    assert _christmas(_in(colouring)) == ["honest_dusk", "honest_parishes", DOORSTEP, scene, KEPT,
                                          "honest_door_abner", "honest_step", "honest_close"]


def test_the_light_version_is_warm_whatever_became_of_kit():
    assert _christmas(_in())[3:5] == ["honest_light", KEPT]


@pytest.mark.parametrize("colouring", ["memories", "sleep", "years", "light"])
@pytest.mark.parametrize(("result", "scene"), [(("wat_kit_grow", "kit_grows"), "honest_kit_grows"),
                                               (("wat_kit_cough", "kit_to_saltcote"), "honest_kit_saltcote"),
                                               (("wat_kit_cough", "wat_easy_end"), "honest_kit_easy_end"),
                                               (("wat_kit_cough", "wat_linctus"), KEPT),
                                               (("wat_kit_cough", "unmet"), KEPT)])
def test_every_version_tells_kit_s_fate_once_by_what_was_done_for_him(colouring: str, result: tuple[str, str], scene: str):
    told = [b for b in _christmas(_in(colouring, results=(result,))) if b.startswith("honest_kit_")]
    assert told == [scene]


@pytest.mark.parametrize("colouring", ["years", "light"])
@pytest.mark.parametrize("cough", ["wat_linctus", "declined"])
def test_kit_s_ring_giving_way_at_michaelmas_changes_what_is_told_of_him(colouring: str, cough: str):
    gave = [b for b in _christmas(_in(colouring, results=(("wat_kit_cough", cough),), hung=False)) if b.startswith("honest_kit_")]
    kept = [b for b in _christmas(_in(colouring, results=(("wat_kit_cough", cough),))) if b.startswith("honest_kit_")]
    assert (gave, kept) == ([GAVE], [KEPT])


def test_the_assessor_knocks_at_the_back_door_because_the_ending_serves_three_parishes():
    w = shipped_world()
    scenes = [s for s in w.content.scenes if s.id in ("cobb_back_door", "cobb_doorstep_linnet", DOORSTEP)]
    assert len(scenes) == 3 and all(s.when is not None and (s.when.conditions[0].fiction, s.when.conditions[0].ending) == ("three_parishes", None)
                                    for s in scenes)
    assert DOORSTEP in _christmas(_in("memories"))
    assert w.content.endings is not None
    carriers = {e.id for e in w.content.endings.endings if "three_parishes" in e.fiction}
    assert carriers == {"honest_prices"}


def test_nothing_of_the_assessor_comes_after_the_ending_day():
    w, state = shipped_world(), _in()
    worked = replace(state, workings=tuple((d, "keeping") for d in range(1, 417)))
    law = w.content.assessor
    assert law is not None
    his = {law.warning, *(s.scene for s in law.stages)}
    after = [b for d in range(ENDING_DAY + 1, 420) for b in slot_beats(replace(worked, day=d), w, d, Slot.MORNING)]
    assert not his & set(after)


@pytest.mark.parametrize(("term", "scene"), [("wat_chestnuts", "honest_terms_chestnuts"),
                                             ("wat_spirits", "honest_terms_spirits"),
                                             ("wat_nothing", "honest_terms_nothing")])
def test_what_you_asked_of_wat_is_how_the_two_of_you_price_the_work(term: str, scene: str):
    paid = _in("years", results=(("wat_kit_renewal", "kit_kept"),), terms=(("wat_kit_renewal", term),))
    assert _christmas(paid)[2] == scene


@pytest.mark.parametrize("door", ["bryony", "abner", "lettice"])
def test_the_second_patron_comes_by_before_the_last_scene(door: str):
    assert _christmas(_in("sleep", door))[-3:] == [f"honest_door_{door}", "honest_step", "honest_close"]


def test_another_ending_shows_none_of_it():
    ours = {s.id for s in shipped_world().content.scenes
            if s.when is not None and any(c.ending == "honest_prices" for c in s.when.conditions)}
    assert "honest_step" in ours and not ours & {b for _, _, b in _seen(walk())}


@pytest.mark.parametrize("bottle", ["cobb_doorstep_made", "cobb_doorstep_linnet", "left"])
def test_the_assessor_knocks_with_exactly_one_price_for_the_bottle_he_asked_after(bottle: str):
    seen = [b for b in _christmas(_in("years", results=(("cobb_bottle", bottle),))) if b.startswith("cobb_")]
    assert seen == [{"cobb_doorstep_made": "cobb_back_door", "cobb_doorstep_linnet": "cobb_doorstep_linnet", "left": "cobb_doorstep_left"}[bottle]]


def _at_cobb() -> State:
    """The walked save, years-coloured, at the Assessor's Christmas knock: the first time it meets him."""
    w, state = shipped_world(), _in("years", "bryony")
    while counter(state, w) != DOORSTEP:
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    return cobb_unmet(state)


def test_the_freeze_lets_the_assessor_s_knock_write_his_first_meeting():
    w, state = shipped_world(), _at_cobb()
    after = apply(state, Next(), w)
    assert [x for x, _ in after.learned[len(state.learned):]] == ["cobb_inspector", "cobb_church_door"]
    assert check_ending(state, after, w) == []


def test_the_freeze_still_refuses_a_meeting_the_knock_did_not_bring():
    w, state = shipped_world(), _at_cobb()
    after = apply(state, Next(), w)
    assert "ivy_widowed" not in {x for x, _ in after.learned[len(state.learned):]}
    assert "learned" in changed_after(state, replace(after, learned=(*after.learned, ("ivy_widowed", after.day))), w)


def test_the_freeze_still_refuses_a_meeting_with_someone_the_command_did_not_bring():
    w, state = shipped_world(), _at_cobb()
    after = apply(state, Next(), w)
    assert "learned" in changed_after(state, replace(after, learned=(*after.learned, ("hob_dairy", after.day))), w)


DOORSTEPS = {"cobb_back_door": "cobb_doorstep_made", "cobb_doorstep_linnet": "cobb_doorstep_linnet", DOORSTEP: DOORSTEP}


def _doorsteps() -> list[Scene]:
    scenes = {s.id: s for s in shipped_world().content.scenes}
    return [scenes[i] for i in DOORSTEPS]


def test_the_three_doorstep_scenes_differ_only_in_the_price_line_and_the_bottle():
    scenes = _doorsteps()
    assert len(scenes) == 3 and differ_beyond(scenes, DOORSTEPS, "cobb_bottle") == []


@pytest.mark.parametrize("drift", ["cast", "lines", "when"])
def test_a_doorstep_scene_that_drifts_from_the_others_is_caught(drift: str):
    first, second, third = _doorsteps()
    assert third.when is not None
    conditions = third.when.conditions
    third = {"cast": replace(third, cast=("cobb",)),
             "lines": replace(third, lines=(*third.lines[:-1], "cobb_says_please", third.lines[-1])),
             "when": replace(third, when=replace(conditions[0], states=conditions[0].states[:-1], also=conditions[1:]))}[drift]
    assert differ_beyond([first, second, third], DOORSTEPS, "cobb_bottle") == [third.id]


CALLING = {"honest_calling", "honest_calling_step"}
"""The calling at dusk where Ebba is out on the causeway (`far`, `near`), and where she already stands at the back step."""


@pytest.mark.parametrize(("workings", "scene"), [(0, "honest_calling"), (3, "honest_calling"), (8, "honest_calling_step")])
def test_the_calling_is_told_once_whichever_post_ebba_stands_at(workings: int, scene: str):
    state = replace(_in(), workings=tuple((d, "forgetting") for d in range(100, 100 + workings)))
    assert [b for _, _, b in _seen(state, ENDING_DAY) if b in CALLING] == [scene]


def test_the_first_line_of_the_herald_and_wat_s_water_line_are_true_whether_or_not_he_taught_the_calling():
    w = shipped_world()
    scenes = {s.id: s for s in w.content.scenes}
    assert scenes["honest_herald"].lines[0] == "honest_herald_call"
    said = {ln.id: ln.spans[0].text for ln in w.content.lines}
    assert said["honest_herald_call"] == "Tonight we call Ebba back. You'll do it, and I'll stand by you."
    assert said["honest_wat_water"] == "The water's low at the landing stage tonight. Fetch something of Ebba's that she loved, and I'll hold the lamp."
    assert scenes["honest_calling_step"].lines[3:5] == ("honest_ebba_comes_step", "honest_sill_step")
