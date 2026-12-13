"""Hob's shared missed exit fits any ailment: it names no latch and no hurt body part (#1100). Serving him a remedy that
misses plays it, whatever he came in with; the visits with an exit of their own keep it."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.minigames.diagnosis import Answer, winners
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
HOBS = [v for v in WORLD.content.visits if v.villager == "hob" and v.leaves.get("missed") == "hob_customer_goes_missed"]
LINE = "Hob says he'll see how he gets on, and goes."


def missing_answer(visit: engine.Visit) -> Answer:
    case = LIB.cases[visit.case or ""]
    return next(Answer(c, r) for c, rs in case.treats.items() for r in rs
                if visit.on_outcome[case.remedy(r).outcome].meets != "real_problem" and Answer(c, r) not in winners(case))


@pytest.mark.parametrize("visit", HOBS, ids=lambda v: v.id)
def test_his_missed_exit_plays_the_plain_line_for_any_ailment(visit: engine.Visit) -> None:
    state = replace(engine.new_game(1, WORLD), day=10, slot=engine.Slot.MORNING, stock=(), next_up=(visit.id,))
    assert engine.counter(state, WORLD) == visit.id
    answer = missing_answer(visit)
    command = engine.Serve(visit.id, answer.condition, answer.remedy)
    lines, _ = said_lines(state, engine.apply(state, command, WORLD), command, WORLD)
    assert "".join(s.text for s in lines[-1].spans) == LINE
