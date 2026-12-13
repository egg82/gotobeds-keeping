"""The two endings serving writes (docs/decisions/counter.md, "A serious case let down is echoed by its ailment"): a
serious pool visit served a reply that misses its real problem is let down `"missed"`, and a pool visit served a `harms`
reply `"harmed"`, both from the day it came."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.minigames.diagnosis import Answer, winners
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
DAY = 10


def _served(visit: str, answer: Answer) -> engine.State:
    state = replace(engine.new_game(1, WORLD), day=DAY, slot=engine.Slot.MORNING, stock=(), next_up=(visit,))
    assert engine.counter(state, WORLD) == visit
    return engine.apply(state, engine.Serve(visit, answer.condition, answer.remedy), WORLD)


def _answer(visit: str, met: bool) -> Answer:
    v = WORLD.content.visit_by_id[visit]
    case = LIB.cases[v.case or ""]
    return next(Answer(c, r) for c, rs in case.treats.items() for r in rs
                if (Answer(c, r) in winners(case)) == met and v.on_outcome[case.remedy(r).outcome].met == met)


def test_a_serious_case_served_a_miss_is_let_down_missed() -> None:
    assert WORLD.cases["hands_festered"].ailment == "festered"
    assert _served("hob_hands_festered", _answer("hob_hands_festered", False)).let_down == (
        ("hob_hands_festered", "missed", DAY),)


def test_a_serious_case_met_is_not_let_down() -> None:
    assert _served("hob_hands_festered", _answer("hob_hands_festered", True)).let_down == ()


def test_an_ordinary_case_served_a_miss_is_not_let_down() -> None:
    visit = "hob_hands_chapped"
    assert WORLD.cases[WORLD.content.visit_by_id[visit].case or ""].ailment is None
    assert _served(visit, _answer(visit, False)).let_down == ()


def test_a_harming_reply_is_let_down_harmed() -> None:
    visit = "ivy_ankles_standing_harvest"
    case = LIB.cases[WORLD.content.visit_by_id[visit].case or ""]
    foxglove = next(Answer(c, r) for c, rs in case.treats.items() for r in rs if case.remedy(r).outcome == "gave_foxglove")
    assert _served(visit, foxglove).let_down == ((visit, "harmed", DAY),)
