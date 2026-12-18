"""The Nine nights ending in the shipped content: the calendar closes the next year's nine nights only once it is the
ending fixed on the save; Bryony sets out at dusk on the first of them, and Ebba comes in on the ninth morning, coloured
by what was spent, with Nan, Bryony's terms and the patron at the door each read through a `when`."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import close_scenes, over
from gotobeds_app.engine.room.dressing import dressing
from gotobeds_app.engine import (EndSlot, Next, Reached, Slot, State, apply, counter, day_facts, is_shut,
                                 preview_end_slot)
from tests.ending_contract.shipped_walk import beats, fixed, overriding, shipped_world, walk

FIRST, NINTH = 408, 417
"""Tuesday 16 March of the next year, the first of the nine nights; Thursday 25 March, Lady Day, the ninth morning."""
YEAR_ONE = range(43, 52)
"""The same nine nights in the first year, worked like any others."""


def _in(colouring: str = "light", door: str = "wat", results: tuple[tuple[str, str], ...] = (),
        terms: tuple[tuple[str, str], ...] = ()) -> State:
    """The walked save with Nine nights fixed on it, coloured so, with `door` at the door."""
    state = walk()
    return replace(state, ending=Reached("nine_nights", "patron", colouring, door),
                   results=overriding(state, results), terms=(*state.terms, *terms))


def _play(state: State, until: int) -> tuple[State, list[tuple[int, str]]]:
    """`state` played on to the day after `until`, every beat seen; with each beat seen after the ending day."""
    w, seen = shipped_world(), list[tuple[int, str]]()
    while state.day <= until and not over(state, w):
        beat = counter(state, w)
        if beat is not None and state.day > 284 and beat not in close_scenes(w.content):
            seen.append((state.day, beat))
        state = apply(state, EndSlot() if beat is None else Next(), w)
    return state, seen


def _at(state: State, day: int) -> list[str]:
    return [b for d, b in _play(state, day)[1] if d == day]


def _dusk() -> State:
    """The Nine nights save at dusk on the first night, Bryony at the counter."""
    w, state = shipped_world(), _in()
    while state.day < FIRST or counter(state, w) is None:
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    return state


def test_the_nine_nights_close_only_in_this_ending_and_only_the_year_after():
    w, nine, shop = shipped_world(), _in(), walk()
    assert shop.ending is not None and shop.ending.id == "the_shop"
    assert all(is_shut(nine, w, d, Slot.NIGHT) for d in range(FIRST, NINTH))
    assert not any(is_shut(nine, w, d, Slot.NIGHT) for d in (*YEAR_ONE, FIRST - 1, NINTH))
    assert not any(is_shut(shop, w, d, Slot.NIGHT) for d in range(FIRST, NINTH))
    assert not is_shut(nine, w, FIRST, Slot.AFTERNOON), "only the nights close"


def test_bryony_sets_out_at_dusk_and_the_skip_passes_the_dark_nights_to_the_ninth_morning():
    w, state = shipped_world(), _dusk()
    assert (state.day, state.slot) == (FIRST, Slot.AFTERNOON) and beats(state) == ["nine_dusk"]
    state = apply(state, Next(), w)
    assert day_facts(state, w, FIRST).closed == (Slot.NIGHT,) and w.calendar.facts(FIRST).closed == ()
    preview = preview_end_slot(state, w)
    assert [d.day for d in preview.skipped] == list(range(FIRST + 1, NINTH))
    assert all(d.closed == (Slot.NIGHT,) for d in preview.skipped) and preview.arrives.day == NINTH
    assert (apply(state, EndSlot(), w).day, preview.next_slot) == (NINTH, Slot.MORNING)


@pytest.mark.parametrize(("colouring", "scene"), [("memories", "nine_memories"), ("sleep", "nine_sleep"),
                                                  ("years", "nine_years")])
def test_ebba_comes_in_on_the_ninth_morning_coloured_by_what_was_spent(colouring: str, scene: str):
    assert _at(_in(colouring), NINTH) == ["nine_mornings", "nine_ebba_in", scene, "nine_door_wat", "nine_close"]


def _worked(workings: int) -> tuple[tuple[int, str], ...]:
    """Forgettings, which cost no years, bringing Ebba as near as `workings` of them do (`WORKINGS_TO_POST`)."""
    return tuple((d, "forgetting") for d in range(100, 100 + workings))


@pytest.mark.parametrize(("workings", "walked"), [(0, True), (3, True), (8, False)])
def test_bryony_walks_out_to_fetch_ebba_only_while_ebba_is_out_on_the_causeway(workings: int, walked: bool):
    """At the back step there is no one out past the third post to fetch (design ruling on #1089, item 5)."""
    beats = {b for _, b in _play(replace(_in(), workings=_worked(workings)), NINTH)[1]}
    assert ({"nine_dusk", "nine_mornings", "nine_ebba_in"} <= beats) is walked
    assert {"nine_dusk", "nine_mornings", "nine_ebba_in"}.isdisjoint(beats) is not walked
    assert "nine_close" in beats


STEP_SCENES = {"nine_dusk_step", "nine_mornings_step", "nine_ebba_in_step"}
FAR_SCENES = {"nine_dusk", "nine_mornings", "nine_ebba_in"}
"""The nine nights where Ebba stands at the back step, and the ones where she is out on the causeway."""


def _stepped(results: tuple[tuple[str, str], ...] = (), terms: tuple[tuple[str, str], ...] = ()) -> State:
    return replace(_in(results=results, terms=terms), workings=_worked(8))


@pytest.mark.parametrize("workings", [0, 3, 8])
def test_the_step_scenes_and_the_far_scenes_never_share_a_save(workings: int):
    beats = {b for _, b in _play(replace(_in(), workings=_worked(workings)), NINTH)[1]}
    assert (STEP_SCENES <= beats) is (workings == 8) and (FAR_SCENES <= beats) is (workings < 8)
    assert STEP_SCENES.isdisjoint(beats) is (workings < 8) and FAR_SCENES.isdisjoint(beats) is (workings == 8)


def test_the_first_night_at_the_step_is_the_one_dusk_scene_and_no_ebba_rider_beside_it():
    assert _at(_stepped(), FIRST) == ["nine_dusk_step"]
    assert not any("ebba_step" in b or b == "ebba_at_step" for b in _at(_stepped(), FIRST) + _at(_stepped(), NINTH))


def test_the_ninth_morning_at_the_step_reads_her_back_and_the_light_asks_after_nan():
    assert _at(_stepped(), NINTH) == ["nine_mornings_step", "nine_ebba_in_step", "nine_light", "nine_light_gran_gone",
                                      "nine_door_wat", "nine_close"]


def test_the_scarf_follows_the_step_dusk_and_only_the_far_dusk_carries_the_sundew_route():
    gran = ("bryony_keep_gran", "gran_kept")
    nothing = _stepped(results=(gran,), terms=(("bryony_keep_gran", "bryony_nothing"),))
    assert _at(nothing, FIRST) == ["nine_dusk_step", "nine_scarf", "nine_nothing_paid"]
    sundew = _stepped(results=(gran,), terms=(("bryony_keep_gran", "bryony_sundew"),))
    assert _at(sundew, FIRST) == ["nine_dusk_step", "nine_scarf"]


def test_the_light_version_asks_after_nan_and_the_answer_follows_her():
    assert _at(_in(), NINTH) == ["nine_mornings", "nine_ebba_in", "nine_light", "nine_light_gran_gone", "nine_door_wat",
                                 "nine_close"]
    kept = _in(results=(("bryony_keep_gran", "gran_kept"),))
    assert _at(kept, NINTH)[2:4] == ["nine_light", "nine_light_gran_alive"]


@pytest.mark.parametrize("door", ["wat", "abner", "lettice"])
def test_the_second_patron_stands_at_the_door_in_the_last_scene(door: str):
    assert _at(_in("years", door), NINTH)[-2:] == [f"nine_door_{door}", "nine_close"]


@pytest.mark.parametrize(("water", "scene"), [("abner_let_go", "nine_door_abner_alone"), ("abner_gate_goodbye", "nine_door_abner_alone"),
                                              ("none", "nine_door_abner"), ("declined", "nine_door_abner"),
                                              ("abner_tonic_again", "nine_door_abner")])
def test_abner_runs_to_tell_maud_only_where_she_is_still_at_home(water: str, scene: str):
    assert _at(_in("years", "abner", results=(("abner_maud_water", water),)), NINTH)[-2:] == [scene, "nine_close"]


def test_nan_s_scarf_and_bryony_s_terms_go_out_with_her_at_dusk():
    gran = ("bryony_keep_gran", "gran_kept")
    assert _at(_in(results=(gran,), terms=(("bryony_keep_gran", "bryony_sundew"),)), FIRST) == [
        "nine_dusk", "nine_scarf", "nine_sundew_paid"]
    assert _at(_in(results=(gran,), terms=(("bryony_keep_gran", "bryony_nothing"),)), FIRST) == [
        "nine_dusk", "nine_scarf", "nine_nothing_paid"]


GRAN_KEPT, SEVENTEEN_KEPT = ("bryony_keep_gran", "gran_kept"), ("bryony_asks_seventeen", "bryony_kept")


@pytest.mark.parametrize(("results", "terms", "shown"), [
    ((GRAN_KEPT, SEVENTEEN_KEPT), (("bryony_keep_gran", "bryony_sundew"), ("bryony_asks_seventeen", "bryony_nothing")),
     "nine_sundew_paid"),
    ((GRAN_KEPT, SEVENTEEN_KEPT), (("bryony_keep_gran", "bryony_nothing"), ("bryony_asks_seventeen", "bryony_sundew")),
     "nine_nothing_paid"),
    ((("bryony_keep_gran", "declined"), ("bryony_keep_cottage", "cottage_kept")),
     (("bryony_keep_cottage", "bryony_sundew"),), None),
])
def test_the_dusk_line_on_bryony_s_terms_reads_what_gran_s_keeping_was_paid_with(
        results: tuple[tuple[str, str], ...], terms: tuple[tuple[str, str], ...], shown: str | None):
    seen = _at(fixed("nine_nights", "patron", "light", "wat", results, terms), FIRST)
    assert [b for b in seen if b in ("nine_sundew_paid", "nine_nothing_paid")] == ([shown] if shown else [])


def test_another_ending_passes_the_nine_nights_with_nothing_shown():
    assert _play(walk(), NINTH)[1] == []


def _written(state: State) -> set[str]:
    return {x for x, _ in state.learned}


def test_ebba_s_line_about_the_low_fen_is_written_once_this_ending_is_fixed_and_in_no_other():
    w = shipped_world()
    nine, shop = _in(), walk()
    after = apply(nine, EndSlot() if counter(nine, w) is None else Next(), w)
    assert "bryony_way_nine_nights" in _written(after) and "bryony_way_nine_nights" not in _written(nine)
    assert "bryony_way_nine_nights" not in _written(_play(shop, NINTH)[0]), "another ending never writes it"


def test_her_line_is_no_piece_of_bryony_s_page_until_it_is_written():
    from gotobeds_app.api.views.ways import ways_view
    from gotobeds_app.engine import progress

    w = shipped_world()
    nine, shop = _in(), walk()
    after = apply(nine, EndSlot() if counter(nine, w) is None else Next(), w)

    def page(state: State):
        return next(p for p in ways_view(state, w) if p.patron.id == "bryony")

    before, grown = page(shop), page(after)
    assert "bryony_way_nine_nights" not in [p.id for p in before.pieces] and before.total == progress(shop, w, "bryony")[1]
    assert "bryony_way_nine_nights" in [p.id for p in grown.pieces]
    assert (grown.total, len(grown.pieces)) == (before.total + 1, len(before.pieces) + 1)


def _sill(state: State, played: bool) -> str | None:
    """What stands on the sill at dusk on the first night, before (or, `played`, after) that dusk's scenes."""
    w = shipped_world()
    while state.day < FIRST or counter(state, w) is None:
        state = apply(state, EndSlot() if counter(state, w) is None else Next(), w)
    while played and counter(state, w) is not None:
        state = apply(state, Next(), w)
    return dressing(state, w)["window.sill"]


def test_the_lamp_is_lit_by_the_dusk_scene_on_either_route_and_gone_once_she_is_in():
    for state in (_in(), _stepped()):
        assert _sill(state, played=False) != "lantern" and _sill(state, played=True) == "lantern"
        assert dressing(_play(state, NINTH)[0], shipped_world())["window.sill"] != "lantern"
