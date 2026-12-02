"""Wat's fourth visit and his tea (story bible, "Wat Fenner", visit 4 and his offer): an easy end owes sleep tea and
lets Kit go when it is handed over, and a Wat whose trust is close only once he has it offers the calling back that
afternoon (the second chance, #268)."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, HandOver, Next, SetAside, apply, counter
from gotobeds_app.engine.standing.ways import reach
from tests.content.test_wat_later_visits import (
    AGAIN, KIT, WORLD, beats_at_counter, morning, serve, to_night, way_open,
)


def test_an_easy_end_owes_sleep_tea_and_its_hand_over_lets_kit_go_whether_or_not_his_ring_still_hung() -> None:
    for wall in ((replace(KIT, due=240 + 365),), ()):
        start = morning(246, results=(("wat_kit_grow", "none"),), wall=wall, stock=(("sleep_tea", 1),))
        owed = serve(start, "wat_kit_cough", "easy_end_kit")
        assert [o.owes for o in owed.ledger] == ["sleep_tea"] and owed.wall == wall
        state = apply(owed, HandOver("wat_kit_cough"), WORLD)
        assert dict(state.results)["wat_kit_cough"] == "wat_easy_end" and "list_wat_easy_end" in dict(state.learned)
        assert state.wall == () and (bool(wall) == (("kit", "let_go") in state.released)) and state.held("sleep_tea") == 0


def test_the_way_stays_open_while_his_return_for_the_tea_can_still_bring_his_trust_to_close() -> None:
    start = morning(246, trust=(("wat", 2),), results=(("wat_kit_grow", "none"),), stock=(("sleep_tea", 1),))
    owed = serve(start, "wat_kit_cough", "easy_end_kit")
    aside = apply(owed, SetAside("wat_kit_cough"), WORLD)
    back = apply(aside, EndSlot(), WORLD)
    assert counter(back, WORLD) == "wat_back_for_tea" and counter(apply(back, Next(), WORLD), WORLD) == AGAIN
    assert way_open(start) and way_open(owed) and way_open(aside)


def test_setting_the_tea_aside_during_ebbas_report_leaves_it_there_and_brings_his_return_then_his_offer_after_noon() -> None:
    reported = ((31, "releasing"), (42, "keeping"), (44, "keeping"), (46, "keeping"), (125, "releasing"),
                (176, "releasing"), (240, "keeping"))  # the seed 1 run's workings: her fifth post's report is due
    start = morning(246, trust=(("bryony", 4),), results=(("wat_kit_grow", "wat_tonic"),), workings=reported,
                    wall=(KIT,), stock=(("sleep_tea", 1),))
    owed = serve(start, "wat_kit_cough", "easy_end_kit")
    assert counter(owed, WORLD) == "ebba_post_5"
    aside = apply(owed, SetAside("wat_kit_cough"), WORLD)
    assert beats_at_counter(aside) == ["ebba_post_5", "ebba_gauge"]
    while counter(aside, WORLD) is not None:
        aside = apply(aside, Next(), WORLD)
    assert beats_at_counter(apply(aside, EndSlot(), WORLD)) == ["wat_back_for_tea", AGAIN]


def test_the_last_chance_date_is_the_morning_his_second_offer_comes_not_kits_due_day() -> None:
    start = morning(246, trust=(("wat", 2),), results=(("wat_kit_grow", "none"),), stock=(("sleep_tea", 1),))
    shown = reach(start, WORLD, "wat")
    assert shown is not None and (shown.risk, shown.by) == ("wat_kit_cough", 246)
    kept_back = to_night(serve(start, "wat_kit_cough", "easy_end_kit"))
    assert [o.visit for o in kept_back.ledger] == ["wat_kit_cough"] and not way_open(kept_back)


def test_the_last_chance_ends_with_that_day_since_his_offer_comes_in_its_afternoon() -> None:
    start = morning(246, trust=(("wat", 2),), results=(("wat_kit_grow", "none"),), stock=(("sleep_tea", 1),))
    shown = reach(start, WORLD, "wat")
    assert shown is not None and (shown.by, shown.slot) == (246, None)
