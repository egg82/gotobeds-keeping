"""The shipped library's `World`: its cases answer as the diagnosis minigame does, in the engine's terms."""
import pytest

from gotobeds_app import engine
from gotobeds_app.content import load_content

LIB = load_content()
WORLD = LIB.world()
CASE = WORLD.cases["bryony_gran_tired"]


def refusal(condition: str, remedy: str) -> str:
    with pytest.raises(engine.Refused) as raised:
        CASE.serve(condition, remedy)
    return raised.value.reason


def test_the_world_holds_the_calendar_content_and_every_case() -> None:
    assert WORLD.calendar is LIB.calendar and WORLD.content is LIB.content
    assert set(WORLD.cases) == set(LIB.cases)


def test_a_case_gives_the_outcome_id_of_the_remedy_cured_or_worsened_alike() -> None:
    assert CASE.serve("bryony_sleepless", "sleep_tea") == "bryony_sleep_tea"   # the truth's condition: cured
    assert CASE.serve("gran_tired", "tonic") == "gran_tonic"                   # not the truth's: worsened


def test_the_minigames_refusal_codes_pass_through() -> None:
    assert refusal("nobody", "tonic") == "unknown_condition"
    assert refusal("gran_tired", "nothing") == "unknown_remedy"


def test_a_remedy_the_grimoire_does_not_list_for_the_condition_fizzles() -> None:
    assert refusal("gran_tired", "cordial") == "fizzled"


def test_the_whole_diagnosis_plays_through_the_engine() -> None:
    state = engine.new_game(1, WORLD)
    assert engine.counter(state, WORLD) == "bryony_gran_tired"
    with pytest.raises(engine.Refused) as raised:
        engine.apply(state, engine.Serve("bryony_gran_tired", "gran_tired", "cordial"), WORLD)
    assert raised.value.reason == "fizzled"
    sleep_tea = engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea")
    with pytest.raises(engine.Refused) as raised:
        engine.apply(state, sleep_tea, WORLD)
    assert raised.value.reason == "not_in_stock"  # the tea is made in the afternoon
    state = engine.apply(state, engine.Next(), WORLD)
    assert engine.counter(state, WORLD) == "wilf_eels"
    state = engine.apply(engine.apply(state, engine.EndSlot(), WORLD), engine.Make("sleep_tea"), WORLD)
    state = engine.apply(state, sleep_tea, WORLD)
    assert state.results[-1] == ("bryony_gran_tired", "bryony_sleep_tea") and state.ledger == ()
