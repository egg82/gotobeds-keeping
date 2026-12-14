"""Each of the five shop-supplied memory forgettings binds one dry sage (#1128): one reed piece that every winning plan
burns is dry sage, so the burn spends one sage whichever way the bundle is solved, and the puzzle is the reed's."""
import pytest

from gotobeds_app.minigames.forget.solver import winners
from gotobeds_app.minigames.forget.rules import reading
from gotobeds_app.services import shipped

LIB = shipped()
RULE = "Dry sage. It burns, and passes fire to every herb tied to it."
PIECES = {"lettice_brother": "door", "wilf_agnes": "agnes", "wilf_agnes_dare": "agnes", "ivy_husband": "months", "tom_bryony": "day", "hob_moss_gone": "step"}


@pytest.mark.parametrize(("case_id", "piece"), PIECES.items())
def test_the_bundle_binds_one_sage_in_a_reed_piece_every_winner_burns(case_id: str, piece: str) -> None:
    case = LIB.forgettings[case_id]
    sage = [h for h in case.herbs if h.ingredient == "sage"]
    assert [(h.id, h.kind, h.rule) for h in sage] == [(piece, "reed", RULE)]
    assert case.binds.count("sage") == 1
    won = winners(case)
    assert won and all(piece in reading(case, p).burnt for p in won), "the spend is the same whichever way it is solved"
