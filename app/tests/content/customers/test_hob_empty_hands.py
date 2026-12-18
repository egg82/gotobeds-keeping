"""Hob leaves with nothing in his hands when he was given nothing (#1165): serving `rest` on his wrong-hours visits plays
an exit of their own that names no remedy, and the shared served exit (which does) stays for every other ailment."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
WRONG_HOURS = ["hob_sleep_wrong_hours", "hob_sleep_wrong_hours_winter", "hob_sleep_wrong_hours_green"]


def served_rest(visit: engine.Visit) -> list[str]:
    case = LIB.cases[visit.case or ""]
    condition = next(c for c, rs in case.treats.items() if "rest" in rs and case.remedy("rest").outcome in visit.on_outcome)
    state = replace(engine.new_game(1, WORLD), day=10, slot=engine.Slot.MORNING, stock=(), next_up=(visit.id,))
    assert engine.counter(state, WORLD) == visit.id
    command = engine.Serve(visit.id, condition, "rest")
    lines, _ = said_lines(state, engine.apply(state, command, WORLD), command, WORLD)
    return [line.id for line in lines]


@pytest.mark.parametrize("visit_id", WRONG_HOURS)
def test_serving_rest_shows_the_empty_handed_exit_and_not_the_shared_one(visit_id: str) -> None:
    said = served_rest(WORLD.content.visit_by_id[visit_id])
    assert said[-1] == "hob_sleep_wrong_hours_goes_served"
    assert "hob_customer_goes_served" not in said
