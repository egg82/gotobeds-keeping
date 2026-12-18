"""Hob's and Ivy's bottle asks, let go: the exit says the ordinary cause, whether the visitor is seen out with `Next` or the
slot is ended with them still at the counter."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.views.said import said_lines
from gotobeds_app.services import shipped

WORLD = shipped().world()
VISITS = {v.id: v for v in WORLD.content.visits}


def _at(visit: str, day: int) -> engine.State:
    who = VISITS[visit].villager
    for slot in engine.Slot:
        state = engine.State(seed=1, day=day, slot=slot, hours_left=engine.SLOT_HOURS[slot], turn=0)
        state = replace(state, trust=((who, 3),), met=(who,))
        try:
            while engine.counter(state, WORLD) != visit:
                state = engine.apply(state, engine.Next(), WORLD)
        except engine.Refused:
            continue
        return state
    raise AssertionError(visit)


@pytest.mark.parametrize("visit, day, text", [("hob_bottle", 30, "No bottle, then"),
                                              ("ivy_bottle", 215, "So you don't think anyone wished them ill")])
@pytest.mark.parametrize("command", [engine.Next(), engine.EndSlot()])
def test_letting_an_ask_go_says_its_left_exit(visit: str, day: int, text: str, command: engine.Command) -> None:
    before = _at(visit, day)
    lines = said_lines(before, engine.apply(before, command, WORLD), command, WORLD)[0]
    assert [x.id for x in lines] == [f"{visit}_goes_left"]
    assert text in "".join(s.text for s in lines[0].spans)
