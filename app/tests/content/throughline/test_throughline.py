"""The shopkeeper's throughline as shipped (docs/story/village/shopkeeper.md, "Beats, keyed on beat ids"): Ebba's chair on
day one, the quiet ninth shutters on day 36, a morning slept through, and the street's silence broken on day 261."""
import random
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, FindClue, Slot, State, World, is_customer, new_game, slot_beats
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.sim import play
from gotobeds_app.sim.branches.shop import shut_door
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
STUCK = tuple((d, "keeping") for d in (2, 9, 16, 23))
"""A keeping in each of the first four weeks, so the readings stick and Cobb stands at his top stage by day 25."""


def day(n: int, **fields: object) -> State:
    return replace(new_game(1, WORLD), day=n, **fields)


def test_her_chair_is_read_on_day_one_once_the_tea_label_has_been() -> None:
    assert not comes(day(1), WORLD, "ebba_chair")
    labelled = day(1, results=(("sleep_tea_label", "seen"),))
    assert comes(labelled, WORLD, "ebba_chair")
    assert not comes(replace(labelled, results=(*labelled.results, ("ebba_chair", "seen"))), WORLD, "ebba_chair"), "once"
    beats = slot_beats(labelled, WORLD, 1, Slot.MORNING)
    assert beats.index("ebba_chair") > beats.index("sleep_tea_label"), "it rides after the day's own beats"


def test_the_ninth_shutters_morning_carries_its_own_scene_and_two_customers_and_nothing_that_rides() -> None:
    state = day(36, workings=STUCK)
    beats = slot_beats(state, WORLD, 36, Slot.MORNING)
    assert beats[0] == "ninth_shutters"
    assert [is_customer(WORLD, b) for b in beats[1:]] == [True, True], beats
    played = {d.day: d for d in LIB.content.days.played}
    assert played[36].quiet and played[36].customers == {Slot.MORNING: 2}


def test_his_seal_is_told_on_its_own_thursday_afternoon_and_never_rides_onto_the_ninth_shutters() -> None:
    state = day(25, workings=STUCK)
    assert "cobb_seals" in slot_beats(state, WORLD, 25, Slot.AFTERNOON)
    assert "cobb_seals" not in slot_beats(replace(state, day=36), WORLD, 36, Slot.MORNING)
    assert "cobb_seals" not in slot_beats(replace(state, day=37), WORLD, 37, Slot.MORNING)


def test_a_morning_slept_through_is_skipped_on_the_ninth_shutters_and_waits_for_the_next_slept_played_morning() -> None:
    slept_36 = day(36, slot=Slot.AFTERNOON, slept=(36,), results=(("ninth_shutters", "seen"),))
    assert "ebba_chair_slept" not in slot_beats(slept_36, WORLD, 36, Slot.AFTERNOON), "no rider on a quiet day"
    after = replace(slept_36, day=41, slept=(36, 41))
    assert "ebba_chair_slept" in slot_beats(after, WORLD, 41, Slot.AFTERNOON) and comes(after, WORLD, "ebba_chair_slept"), \
        "the next played morning that was slept through"
    awake = replace(after, slept=(36,))
    assert not comes(awake, WORLD, "ebba_chair_slept"), "an earlier slept morning does not carry over"
    assert not comes(replace(after, results=(("ebba_chair_slept", "seen"),)), WORLD, "ebba_chair_slept"), "once"


@pytest.mark.parametrize(("results", "clues", "told", "untold", "column"), [
    ((), (), False, True, False),
    ((("abner_offer", "left"),), (), True, False, False),
    ((), (("ebba", 9),), False, True, True),
    ((("abner_offer", "left"),), (("ebba", 9),), True, False, True),
])
def test_the_street_knew_comes_in_the_variant_the_save_earned(results: tuple[tuple[str, str], ...], clues: tuple[tuple[str, int], ...],
                                                               told: bool, untold: bool, column: bool) -> None:
    state = day(261, results=results, clues=clues)
    assert [comes(state, WORLD, b) for b in ("amos_street_knew_told", "amos_street_knew_untold", "amos_street_knew_58s")] == [
        told, untold, column]
    assert comes(state, WORLD, "amos_street_knew_chair"), "the chair is turned on every variant"


def test_a_run_that_finds_her_clue_hears_the_column_on_day_261_and_one_that_never_opens_the_back_room_still_hears_it() -> None:
    """The simulator never finds a clue, so the run is forced to on the first morning: the branch is covered here."""
    for finds in (False, True):
        asked = [False]

        def using(state: State, library: Library, world: World, rng: random.Random) -> Command:
            if finds and not asked[0]:
                asked[0] = True
                return FindClue("ebba")
            return shut_door(state, library, world, rng)
        run = play(LIB, 1, "shop", 262, using=using, checked=False)
        seen = dict(run.state.results)
        assert "amos_street_knew_untold" in seen and "amos_street_knew_chair" in seen, "The shop route still runs on day 261"
        assert ("amos_street_knew_58s" in seen) is finds


def test_the_apron_is_filled_in_both_everyone_else_versions_and_nowhere_else() -> None:
    scene = next(s for s in LIB.content.scenes if s.id == "allright_apron")
    assert scene.when is not None and scene.when.ending == "everyone_else" and set(scene.when.states) == {"sleep", "light"}
