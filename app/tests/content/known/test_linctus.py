"""The shop's chest linctus as shipped (#1034): known from Nan's day-9 asking, made with Amos's honey, which comes only on
his three settling visits, the shop's endings told apart by whether any was made, and Nan taking one off the shelf on
day 33 (#1100)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (WEEK_DAYS, EndSlot, Make, Next, Open, Refused, Slot, State, apply, counter, holds, new_game, offered,
                                 preview_end_slot, settle_trade, unsourced, when_of)
from gotobeds_app.engine.stock import put
from gotobeds_app.engine.passing.empty import passes
from gotobeds_app.engine.standing.recipes import recipe_known
from gotobeds_app.services import shipped
from gotobeds_app.sim.previews import check_end_slot

from tests.guided import unheld

LIB = shipped()
WORLD = LIB.world()
CONTENT = LIB.content
LINCTUS = next(r for r in CONTENT.recipes if r.id == "linctus")
HONEY_DAYS = {9, 156, 198}
PAIRS = (("shop_last_morning", "shop_last_morning_unmade"), ("shop_new_label", "shop_new_label_unmade"))
"""Each ending scene with linctus made, and its sibling with none."""


def _on(day: int, slot: Slot, stock: tuple[tuple[str, int], ...] = ()):
    return replace(new_game(1, WORLD), day=day, slot=slot, stock=stock)


def test_linctus_is_known_from_nans_asking_on_day_nine_afternoon_and_not_before() -> None:
    assert (LINCTUS.known_day, LINCTUS.known_slot) == (9, Slot.AFTERNOON)
    assert "nan_in_for_linctus" in next(d for d in CONTENT.days.played if d.day == 9).beats[Slot.AFTERNOON]
    assert not recipe_known(_on(2, Slot.AFTERNOON), WORLD, LINCTUS)
    assert not recipe_known(_on(9, Slot.MORNING), WORLD, LINCTUS)
    assert recipe_known(_on(9, Slot.AFTERNOON), WORLD, LINCTUS) and recipe_known(_on(10, Slot.MORNING), WORLD, LINCTUS)


def test_honey_is_offered_only_on_amoss_three_days() -> None:
    assert {d for d in range(1, max(d.day for d in CONTENT.days.played) + 1) if offered(WORLD, "honey", d)} == HONEY_DAYS


def test_amoss_visit_takes_a_packet_of_sleep_tea_for_a_jar_and_leaves_the_jar_all_the_same_with_none() -> None:
    visit = CONTENT.visit_by_id["amos_honey_winter"]
    assert visit.settles and visit.offers == ("honey",) and visit.wants == ("sleep_tea",)
    traded = settle_trade(_on(9, Slot.MORNING, (("sleep_tea", 2),)), visit)
    assert (traded.held("honey"), traded.held("sleep_tea"), dict(traded.results)[visit.id]) == (1, 1, "traded")
    left = settle_trade(_on(9, Slot.MORNING), visit)
    assert (left.held("honey"), left.held("sleep_tea"), dict(left.results)[visit.id]) == (1, 0, "left")


def test_the_first_linctus_made_writes_nans_warmed_honey_into_the_grimoire() -> None:
    entry = "nan_linctus_warm"
    state = _on(9, Slot.AFTERNOON, (("honey", 1), ("sage", 1)))
    assert entry not in dict(state.learned)
    made = apply(state, Make("linctus"), WORLD)
    assert dict(made.learned)[entry] == 9 and made.held("linctus") == 1


def test_each_ending_with_linctus_made_and_its_sibling_with_none_are_exclusive_on_made() -> None:
    scenes = CONTENT.scene_by_id
    made, unmade = _on(284, Slot.MORNING), _on(284, Slot.MORNING)
    made = replace(made, made=(("linctus", 1),))
    for with_it, without in PAIRS:
        a, b = scenes[with_it].when, scenes[without].when
        assert a is not None and b is not None
        rest_a = [c for c in a.conditions if c.made is None]
        rest_b = [c for c in b.conditions if c.made is None]
        assert rest_a == rest_b and len(rest_a) == len(a.conditions) - 1, with_it
        [ma] = [c for c in a.conditions if c.made == "linctus"]
        [mb] = [c for c in b.conditions if c.made == "linctus"]
        assert (holds(made, WORLD, ma), holds(made, WORLD, mb)) == (True, False), with_it
        assert (holds(unmade, WORLD, ma), holds(unmade, WORLD, mb)) == (False, True), with_it


def test_nans_want_is_sourced_in_time_and_the_load_check_would_fire_on_an_input_no_lot_brings_that_week() -> None:
    """The load-time check (`content/supply_checks.py`, `scenes[i].wants`) asks `unsourced` over the week from the scene's
    day: honey, brought by no sourcing, is skipped, and sage comes from the herb bed. A lot-only input fails it."""
    want = CONTENT.scene_by_id["nan_in_for_linctus"].wants
    assert want is not None and want.recipe == "linctus"
    assert unsourced(WORLD, LINCTUS.inputs, 9, 9 + WEEK_DAYS - 1) == ()
    assert unsourced(WORLD, (("honey", 1), ("camphor", 1)), 9, 9 + WEEK_DAYS - 1) == ("camphor",)


def test_day_seven_afternoon_passes_for_a_save_holding_valerian_with_amoss_settling_trade_two_days_ahead() -> None:
    assert "amos_honey_winter" in next(d for d in CONTENT.days.played if d.day == 9).beats[Slot.MORNING]
    assert passes(_on(7, Slot.AFTERNOON, (("valerian", 1),)), WORLD)


def test_day_nine_morning_is_wat_then_amoss_trade_then_two_pool_customers() -> None:
    day = next(d for d in CONTENT.days.played if d.day == 9)
    assert day.beats[Slot.MORNING] == ("wat_kit_renewal", "amos_honey_winter") and day.customers[Slot.MORNING] == 2


def _walk_to(state: State, stop: str, day: int) -> State:
    """`state` played with `Next` and `EndSlot` until `stop` is at the counter on `day`, or past `day`."""
    for _ in range(5000):
        beat = counter(state, WORLD)
        if state.day > day or (beat == stop and state.day == day):
            return state
        try:
            state = apply(state, unheld(state, WORLD, Next() if beat is not None else EndSlot()), WORLD)
        except Refused:
            state = apply(state, unheld(state, WORLD, Next()), WORLD)
    raise RuntimeError("never reached")


def _linctus_made_on_day_nine() -> State:
    state = _walk_to(new_game(1, WORLD), "nan_in_for_linctus", 9)
    state = apply(state, Next(), WORLD)
    return apply(put(state, (("sage", 1),)), Make("linctus"), WORLD)


def test_linctus_made_before_day_33_leaves_the_shelf_when_nan_comes_for_it() -> None:
    state = _linctus_made_on_day_nine()
    assert state.held("linctus") == 1
    seen = _walk_to(state, "nan_in_sitting", 33)
    after = apply(seen, Next(), WORLD)
    assert after.results[-1][0] == "nan_in_sitting" and after.held("linctus") == 0


def test_with_none_held_she_is_seen_and_nothing_leaves_the_shelf() -> None:
    seen = _walk_to(new_game(1, WORLD), "nan_in_sitting", 33)
    after = apply(seen, Next(), WORLD)
    assert after.held("linctus") == 0 and after.results[-1] == ("nan_in_sitting", "seen")


@pytest.mark.parametrize("held", [0, 1])
def test_ending_the_slot_on_nan_with_a_jar_held_is_what_the_end_slot_check_expects(held: int) -> None:
    before = _on(33, Slot.AFTERNOON, (("linctus", held),) if held else ())
    assert counter(before, WORLD) == "nan_in_sitting"
    preview, after = preview_end_slot(before, WORLD), apply(before, EndSlot(), WORLD)
    assert (("nan_in_sitting", "handed") in after.results, after.held("linctus")) == (bool(held), 0)
    assert check_end_slot(before, after, preview, WORLD) == []


def test_ending_the_slot_with_nan_behind_another_beat_leaves_the_jar_and_the_end_slot_check_agrees() -> None:
    before = replace(_on(33, Slot.AFTERNOON, (("linctus", 1),)), ledger=(Open("josiah_fog_cough", 33, "fog_syrup", "josiah_syrup", set_aside=True),),
                     next_up=("josiah_back_for_syrup",))
    assert counter(before, WORLD) == "josiah_back_for_syrup"
    preview, after = preview_end_slot(before, WORLD), apply(before, EndSlot(), WORLD)
    assert "nan_in_sitting" in [a.beat for a in preview.ahead]
    assert ("nan_in_sitting", "handed") not in after.results and after.held("linctus") == 1
    assert check_end_slot(before, after, preview, WORLD) == []


def test_the_kept_epilogues_read_the_handed_over_jar_not_a_made_count() -> None:
    kept = replace(new_game(1, WORLD), results=(("bryony_keep_gran", "gran_kept"), ("nan_back_step_knees", "seen"), ("nan_back_step_knees", "handed")),
                   made=(), day=300)
    said = replace(kept, results=kept.results[:2])
    assert holds(kept, WORLD, when_of(WORLD, "epi_gran_kept_warm")) and not holds(kept, WORLD, when_of(WORLD, "epi_gran_kept_without"))
    assert holds(said, WORLD, when_of(WORLD, "epi_gran_kept_without")) and not holds(said, WORLD, when_of(WORLD, "epi_gran_kept_warm"))
