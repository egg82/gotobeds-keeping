"""A scene the slot or day ended over before it reached the counter can come back and be shown (`State.passed` keeps it
only until it does): whoever it brought is met then, so a second scene of theirs that day opens with no second arrival
(engine/standing/met.py)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import arriving, met, new_game
from gotobeds_app.engine.counter.visits import go
from gotobeds_app.services import shipped


@pytest.mark.xfail(strict=True, reason="a scene passed over once and shown later is still listed as passed, so unmet (#477)")
def test_a_scene_passed_over_and_later_shown_meets_its_cast() -> None:
    w = shipped().world()
    start = new_game(1, w)
    passed = replace(start, results=(("cobb_weighs", "seen"),), passed=("cobb_weighs",))
    assert "cobb" not in met(passed, w.content)
    shown = go(passed, w, "cobb_weighs")
    assert "cobb" in met(shown, w.content)
    assert arriving(shown, w.content, ("cobb",)) == ()
