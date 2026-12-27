"""The last-chance date and the open way the page shows (`engine/standing/ways.py`, `reach`), over an easy end that owes Wat
his sleep tea: his way reads open only while the tea can still reach him before his second offer comes that afternoon."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, SetAside, Slot, State, apply
from gotobeds_app.engine.standing.ways import reach
from tests.content.at_counter import WORLD, beats_at_counter, morning, serve, way_open

TEA = (("sleep_tea", 1),)


def day_247(**fields: object) -> State:
    """Day 247's morning with Wat's trust one short of close and Kit kept through the third visit."""
    return morning(247, trust=(("wat", 2),), results=(("wat_kit_grow", "none"),), **fields)


def test_his_way_reads_closed_once_he_can_no_longer_call_back_before_his_offer() -> None:
    owed = serve(day_247(), "wat_kit_cough", "easy_end_kit")
    afternoon = apply(owed, EndSlot(), WORLD)
    assert way_open(owed) and afternoon.slot is Slot.AFTERNOON and not way_open(afternoon)
    late = apply(replace(afternoon, stock=TEA), SetAside("wat_kit_cough"), WORLD)
    assert not way_open(late) and beats_at_counter(late) == []


def test_the_last_chance_date_is_the_day_his_second_offer_comes_not_kits_due_day() -> None:
    shown = reach(day_247(), WORLD, "wat")
    assert shown is not None and (shown.risk, shown.by) == ("wat_kit_cough", 247)
    kept_back = apply(apply(serve(day_247(), "wat_kit_cough", "easy_end_kit"), EndSlot(), WORLD), EndSlot(), WORLD)
    assert (kept_back.day, [o.visit for o in kept_back.ledger]) == (248, ["wat_kit_cough"]) and not way_open(kept_back)


def test_the_last_chance_is_the_whole_day_until_the_tea_is_owed_then_only_its_morning() -> None:
    shown = reach(day_247(), WORLD, "wat")
    assert shown is not None and (shown.by, shown.slot) == (247, None)  # Saltcote, served from the wall after noon
    owed = reach(serve(day_247(), "wat_kit_cough", "easy_end_kit"), WORLD, "wat")
    assert owed is not None and (owed.risk, owed.by, owed.slot) == ("wat_kit_cough", 247, Slot.MORNING)
