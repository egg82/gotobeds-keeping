"""An ending's big act is a line with an `act` (the words of the button on the card before it, `Line.act`). A scene never
opens on one (`act_opens_scene`, `content/endings/act_checks.py`)."""
from dataclasses import replace

from gotobeds_app.content.endings.act_checks import check_acts
from tests.ending_contract.shipped_walk import shipped_world


def test_no_scene_opens_on_an_act_and_the_check_would_say_so():
    content = shipped_world().content
    assert list(check_acts(content)) == []
    first = next(s for s in content.scenes if s.id == "honest_calling_step")
    opener = replace(first, id="opens_on_act", lines=("honest_sealed", *first.lines[:2]))
    planted = replace(content, scenes=(*content.scenes, opener))
    assert [(p.where, p.reason) for p in check_acts(planted)] == [(f"scenes[{len(content.scenes)}].lines[0]", "act_opens_scene")]
