"""The rest of week one in the shipped content, through the engine: Wilf's eel dare on day two's night, and Bryony's
second visit on day four, after the scene that says what her first remedy came to."""
from collections.abc import Callable

from gotobeds_app import engine
from gotobeds_app.content import load_content
from gotobeds_app.minigames.diagnosis import check_case

LIB = load_content()
WORLD = LIB.world()
SLEEP_TEA = engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea")


def until(state: engine.State, done: Callable[[engine.State], bool]) -> engine.State:
    """`state` with each beat let go, or the slot ended, until `done` holds."""
    for _ in range(60):
        if done(state):
            return state
        state = engine.apply(state, engine.Next() if engine.counter(state, WORLD) else engine.EndSlot(), WORLD)
    raise AssertionError("never reached")


def at(beat: str) -> Callable[[engine.State], bool]:
    return lambda s: engine.counter(s, WORLD) == beat


def test_the_dare_comes_on_day_twos_night_whether_or_not_wilf_traded_his_eel() -> None:
    night = next(d for d in LIB.content.days.played if d.day == 2).beats[engine.Slot.NIGHT]
    assert night == ("wilf_eel_dare",) and LIB.content.days.unplaced == ()
    for start in (engine.replay(1, (), WORLD),
                  until(engine.replay(1, (), WORLD), at("wilf_eels"))):
        if engine.counter(start, WORLD) == "wilf_eels":
            start = engine.apply(start, engine.Trade("wilf_eels"), WORLD)
        dare = until(start, at("wilf_eel_dare"))
        assert (dare.day, dare.slot) == (2, engine.Slot.NIGHT)


def test_bryonys_second_visit_follows_what_her_first_remedy_came_to() -> None:
    morning = next(d for d in LIB.content.days.played if d.day == 4).beats[engine.Slot.MORNING]
    assert morning[-1] == "bryony_tom_cough"
    tea = engine.replay(1, (SLEEP_TEA, engine.EndSlot(), engine.Make("sleep_tea"),
                            engine.HandOver("bryony_gran_tired")), WORLD)
    slept = until(tea, at("bryony_slept"))
    assert (slept.day, slept.slot) == (4, engine.Slot.MORNING)
    assert engine.counter(engine.apply(slept, engine.Next(), WORLD), WORLD) == "bryony_tom_cough"


def test_her_second_case_steps_past_the_guided_one_with_a_mark_that_is_no() -> None:
    visit = next(v for v in LIB.content.visits if v.id == "bryony_tom_cough")
    first = LIB.cases["bryony_gran_tired"]
    case = LIB.cases[visit.case or ""]
    verdict = check_case(case)
    assert verdict.ok and not visit.guided and visit.due_in_days == 3
    assert len(case.features) >= len(first.features) and "no" in case.truth.values()
    assert "no" not in first.truth.values()
    [win] = verdict.winners
    assert visit.on_outcome[case.remedy(win.remedy).outcome].meets == "real_problem"
    assert {r.meets for r in visit.on_outcome.values()} == {"real_problem", "request", "neither"}


def test_the_honest_answer_closes_her_visit_and_owes_nothing() -> None:
    state = until(engine.replay(1, (), WORLD), at("bryony_tom_cough"))
    served = engine.apply(state, engine.Serve("bryony_tom_cough", "bryony_unwilling", "tonic_told"), WORLD)
    assert served.results[-1] == ("bryony_tom_cough", "bryony_told")
    assert all(o.visit != "bryony_tom_cough" for o in served.ledger)
