"""The rest of week one in the shipped content, through the engine: Wilf's eel dare on day two's night, and Bryony's
second visit on day four, after the scene that says what her first remedy came to, and day seven's walk home (#456)."""
from collections.abc import Callable
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.services import shipped
from gotobeds_app.minigames.diagnosis import check_case
from tests.guided import unheld

LIB = shipped()
WORLD = LIB.world()
SLEEP_TEA = engine.Serve("bryony_gran_tired", "bryony_sleepless", "sleep_tea")


def until(state: engine.State, done: Callable[[engine.State], bool]) -> engine.State:
    """`state` with each beat let go, or the slot ended, until `done` holds."""
    for _ in range(60):
        if done(state):
            return state
        state = engine.apply(state, unheld(state, WORLD, engine.Next() if engine.counter(state, WORLD) else engine.EndSlot()), WORLD)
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
    assert {w.remedy for w in verdict.winners} == {"tonic_told", "tonic_gran"}
    assert all(visit.on_outcome[case.remedy(w.remedy).outcome].meets == "real_problem" for w in verdict.winners)
    assert {r.meets for r in visit.on_outcome.values()} == {"real_problem", "request", "neither"}


def test_the_honest_answer_closes_her_visit_and_owes_nothing() -> None:
    state = until(engine.replay(1, (), WORLD), at("bryony_tom_cough"))
    served = engine.apply(state, engine.Serve("bryony_tom_cough", "bryony_unwilling", "tonic_told"), WORLD)
    assert served.results[-1] == ("bryony_tom_cough", "bryony_told")
    assert all(o.visit != "bryony_tom_cough" for o in served.ledger)


DAY7 = next(d for d in LIB.content.days.played if d.day == 7)


def last_line_backdrop(scenes: tuple[engine.Scene, ...], lines: tuple[engine.Line, ...], band: str) -> str | None:
    """The backdrop of the last line the day's morning plays for a Bryony in `band`."""
    by_id = {s.id: s for s in scenes}
    played = [s for s in (by_id[b] for b in DAY7.beats[engine.Slot.MORNING])
              if s.when is None or (s.when.trust == "bryony" and band in s.when.states)]
    assert played and played[0].id == "walk_to_third_post"
    return next(ln.backdrop for ln in lines if ln.id == played[-1].lines[-1])


@pytest.mark.parametrize("band", engine.BANDS)
def test_every_band_ends_the_walk_indoors(band: str) -> None:
    assert last_line_backdrop(LIB.content.scenes, LIB.content.lines, band) == "counter"


def test_a_band_whose_walk_ends_on_the_window_is_caught() -> None:
    lines = tuple(replace(ln, backdrop="window") if ln.id == "walk_coat_hook" else ln for ln in LIB.content.lines)
    assert last_line_backdrop(LIB.content.scenes, lines, "even") == "window"
    assert last_line_backdrop(LIB.content.scenes, lines, "close") == "counter"

