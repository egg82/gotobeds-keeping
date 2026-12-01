"""The shipped days one and two through the engine: Bryony's sleep tea is promised at her diagnosis in day one's
morning, made in the afternoon and handed over then; Wilf trades his eel that night; salting the kept eel on day two's
afternoon leaves it as it was."""
import pytest

from gotobeds_app import engine
from gotobeds_app.content import load_content

WORLD = load_content().world()
SLEEP_TEA = engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea")


def play(*commands: engine.Command) -> engine.State:
    return engine.replay(1, commands, WORLD)


def refusal(state: engine.State, command: engine.Command) -> str:
    with pytest.raises(engine.Refused) as raised:
        engine.apply(state, command, WORLD)
    return raised.value.reason


def test_the_morning_diagnosis_promises_the_tea_but_it_cannot_be_made_or_handed_over_yet() -> None:
    morning = play(SLEEP_TEA)
    assert morning.ledger == (engine.Open("bryony_gran_tired", 13, "sleep_tea", "bryony_sleep_tea"),)
    assert refusal(morning, engine.HandOver("bryony_gran_tired")) == "not_in_stock"
    assert refusal(morning, engine.Make("sleep_tea")) == "unknown_recipe"
    assert engine.makeable(morning, WORLD) == ()


def test_day_ones_afternoon_makes_the_tea_from_valerian_and_hands_it_to_bryony() -> None:
    afternoon = play(SLEEP_TEA, engine.EndSlot())
    assert engine.counter(afternoon, WORLD) == "sleep_tea_label"
    assert [r.id for r in engine.makeable(afternoon, WORLD)] == ["sleep_tea"]
    made = engine.apply(afternoon, engine.Make("sleep_tea"), WORLD)
    assert (made.held("valerian"), made.held("sleep_tea")) == (0, 1)
    assert made.hours_left == afternoon.hours_left - 2
    handed = engine.apply(made, engine.HandOver("bryony_gran_tired"), WORLD)
    assert handed.results[-1] == ("bryony_gran_tired", "bryony_sleep_tea")
    assert handed.held("sleep_tea") == 0 and handed.ledger == ()


def test_the_other_remedies_need_nothing_made() -> None:
    assert play(engine.Serve("bryony_gran_tired", "gran_tired", "tonic")).results == (("bryony_gran_tired", "gran_tonic"),)


def test_wilf_and_josiah_are_paid_from_day_ones_stock_and_bring_the_eel_and_salt() -> None:
    day_two = play(engine.Next(), engine.EndSlot(), engine.EndSlot(), engine.Trade("wilf_eels"), engine.EndSlot(),
                   engine.Trade("josiah_cart"))
    assert (day_two.held("cold_eel"), day_two.held("salt")) == (1, 1)
    assert (day_two.held("reed_salve"), day_two.held("bottled_stock")) == (0, 0)


def test_salting_the_kept_eel_on_day_two_leaves_it_and_uses_the_salt() -> None:
    afternoon = play(engine.Next(), engine.EndSlot(), engine.EndSlot(), engine.Trade("wilf_eels"), engine.EndSlot(),
                     engine.Trade("josiah_cart"), engine.EndSlot())
    assert [r.id for r in engine.makeable(afternoon, WORLD)] == ["sleep_tea", "salt_eel"]  # the valerian is still here
    salted = engine.apply(afternoon, engine.Make("salt_eel"), WORLD)
    assert (salted.held("cold_eel"), salted.held("salt"), salted.held("salted_eel")) == (1, 0, 0)
    recipe = next(r for r in WORLD.content.recipes if r.id == "salt_eel")
    assert engine.stopped(WORLD, recipe) and recipe.unchanged is not None
    line = next(x for x in WORLD.content.lines if x.id == recipe.unchanged)
    assert (line.speaker, line.source) == ("shop", "draft")


def test_without_wilfs_trade_there_is_no_eel_to_salt() -> None:
    afternoon = play(engine.EndSlot(), engine.EndSlot(), engine.EndSlot(), engine.Trade("josiah_cart"), engine.EndSlot())
    assert refusal(afternoon, engine.Make("salt_eel")) == "not_in_stock"
