"""Wat's fourth visit and his tea (story bible, "Wat Fenner", visit 4 and his offer): an easy end owes sleep tea and
lets Kit go when it is handed over, at once when the shop has the tea, else when he calls back for it, and a Wat whose
trust is close only once he has it offers the calling back that afternoon (the second chance, #268). His way reads open
only while the tea can still reach him before that offer comes."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, HandOver, Next, SetAside, Slot, State, apply, counter
from gotobeds_app.engine.standing.ways import reach
from tests.content.test_wat_later_visits import (
    AGAIN, KIT, WORLD, beats_at_counter, morning, serve, way_open,
)

TEA = (("sleep_tea", 1),)


def day_246(**fields: object) -> State:
    """Day 246's morning with Wat's trust one short of close and Kit kept through the third visit."""
    return morning(246, trust=(("wat", 2),), results=(("wat_kit_grow", "none"),), **fields)


def test_served_with_the_tea_on_the_shelf_he_takes_it_then_and_kit_is_let_go_whether_or_not_his_ring_still_hung() -> None:
    for wall in ((replace(KIT, due=240 + 365),), ()):
        state = serve(morning(246, results=(("wat_kit_grow", "none"),), wall=wall, stock=TEA), "wat_kit_cough", "easy_end_kit")
        assert state.ledger == () and dict(state.results)["wat_kit_cough"] == "wat_easy_end"
        assert "list_wat_easy_end" in dict(state.learned) and state.held("sleep_tea") == 0
        assert state.wall == () and (bool(wall) == (("kit", "let_go") in state.released))


def test_served_with_no_tea_he_is_owed_it_and_its_hand_over_lets_kit_go() -> None:
    owed = serve(morning(246, results=(("wat_kit_grow", "none"),), wall=(KIT,)), "wat_kit_cough", "easy_end_kit")
    assert [o.owes for o in owed.ledger] == ["sleep_tea"] and owed.wall == (KIT,)
    state = apply(replace(owed, stock=TEA), HandOver("wat_kit_cough"), WORLD)
    assert dict(state.results)["wat_kit_cough"] == "wat_easy_end" and ("kit", "let_go") in state.released


def test_the_tea_in_hand_brings_his_offer_that_afternoon() -> None:
    handed = serve(day_246(stock=TEA), "wat_kit_cough", "easy_end_kit")
    assert way_open(handed) and beats_at_counter(apply(handed, EndSlot(), WORLD)) == [AGAIN]


def test_the_tea_set_aside_that_morning_brings_his_return_then_his_offer() -> None:
    owed = serve(day_246(), "wat_kit_cough", "easy_end_kit")
    aside = apply(replace(owed, stock=TEA), SetAside("wat_kit_cough"), WORLD)
    back = apply(aside, EndSlot(), WORLD)
    assert counter(back, WORLD) == "wat_back_for_tea" and counter(apply(back, Next(), WORLD), WORLD) == AGAIN
    assert way_open(owed) and way_open(aside) and way_open(back)
    shown = reach(aside, WORLD, "wat")
    assert shown is not None and shown.risk is None  # set aside, it never lapses: nothing is left to do by a date


def test_his_way_reads_closed_once_he_can_no_longer_call_back_before_his_offer() -> None:
    owed = serve(day_246(), "wat_kit_cough", "easy_end_kit")
    afternoon = apply(owed, EndSlot(), WORLD)
    assert way_open(owed) and afternoon.slot is Slot.AFTERNOON and not way_open(afternoon)
    late = apply(replace(afternoon, stock=TEA), SetAside("wat_kit_cough"), WORLD)
    assert not way_open(late) and beats_at_counter(late) == []


def test_setting_the_tea_aside_during_ebbas_report_leaves_it_there_and_brings_his_return_then_his_offer_after_noon() -> None:
    reported = ((31, "releasing"), (42, "keeping"), (44, "keeping"), (46, "keeping"), (125, "releasing"),
                (176, "releasing"), (240, "keeping"))  # the seed 1 run's workings: her fifth post's report is due
    start = morning(246, trust=(("bryony", 4),), results=(("wat_kit_grow", "wat_tonic"),), workings=reported,
                    wall=(KIT,))
    owed = serve(start, "wat_kit_cough", "easy_end_kit")
    assert counter(owed, WORLD) == "ebba_post_5"
    aside = apply(replace(owed, stock=TEA), SetAside("wat_kit_cough"), WORLD)
    assert beats_at_counter(aside) == ["ebba_post_5", "ebba_gauge"]
    while counter(aside, WORLD) is not None:
        aside = apply(aside, Next(), WORLD)
    assert beats_at_counter(apply(aside, EndSlot(), WORLD)) == ["wat_back_for_tea", AGAIN]


def test_the_last_chance_date_is_the_day_his_second_offer_comes_not_kits_due_day() -> None:
    shown = reach(day_246(), WORLD, "wat")
    assert shown is not None and (shown.risk, shown.by) == ("wat_kit_cough", 246)
    kept_back = apply(apply(serve(day_246(), "wat_kit_cough", "easy_end_kit"), EndSlot(), WORLD), EndSlot(), WORLD)
    assert (kept_back.day, [o.visit for o in kept_back.ledger]) == (247, ["wat_kit_cough"]) and not way_open(kept_back)


def test_the_last_chance_is_the_whole_day_until_the_tea_is_owed_then_only_its_morning() -> None:
    shown = reach(day_246(), WORLD, "wat")
    assert shown is not None and (shown.by, shown.slot) == (246, None)  # Saltcote, served from the wall after noon
    owed = reach(serve(day_246(), "wat_kit_cough", "easy_end_kit"), WORLD, "wat")
    assert owed is not None and (owed.risk, owed.by, owed.slot) == ("wat_kit_cough", 246, Slot.MORNING)
