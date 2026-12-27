"""The state after Nan's cough is served rightly or wrongly on day 2."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.minigames.diagnosis import Answer, winners
from gotobeds_app.services import shipped

W = shipped().world()


def served(right: bool) -> engine.State:
    visit = W.content.visit_by_id["nan_cough_chesty"]
    case = shipped().cases[visit.case or ""]
    won = winners(case)
    a = next(Answer(c, r) for c, rs in case.treats.items() for r in rs if (Answer(c, r) in won) == right)
    state = replace(engine.new_game(1, W), day=2, next_up=("nan_cough_chesty",))
    return engine.apply(state, engine.Serve("nan_cough_chesty", a.condition, a.remedy), W)
