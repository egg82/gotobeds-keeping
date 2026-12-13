"""A `when` on `lapsed` is steered (`sim/branches/steering/lapsed.py`): a run aimed at a promise makes it and lets it lapse, and a
run on `"never"` keeps it, so a scene on the first played day after the due day comes in each; one placed before the
promise can lapse never comes."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Days, Scene, Slot, When
from gotobeds_app.sim import check_branches
from tests.sim_contract.lib import library

AFTER_DUE = 16
"""The first played day after wat_kit_renewal's due day."""
BEFORE_DUE = 12


def _probe(state: str, day: int) -> Library:
    content = library().content
    lines = content.scene_by_id["echo_hob_kit_talking"]
    scene = Scene("lapse_probe", lines.cast, lines.lines, "draft", When(None, (state,), lapsed=("wat_kit_renewal",)))
    days = Days(tuple(replace(d, beats={**d.beats, Slot.MORNING: (scene.id, *d.beats[Slot.MORNING])}) if d.day == day else d
                      for d in content.days.played), content.days.unplaced)
    return replace(library(), content=replace(content, scenes=(*content.scenes, scene), days=days))


@pytest.mark.parametrize("state", ["wat_renew", "never"])
def test_a_scene_on_a_lapsed_promise_comes_when_steered_to_it(state: str) -> None:
    [branch] = check_branches(_probe(state, AFTER_DUE), frozenset({"lapse_probe"}), checked=False)
    assert (branch.state, branch.came, branch.failures) == (state, True, ())


def test_a_scene_placed_before_the_promise_can_lapse_fails_its_branch() -> None:
    [branch] = check_branches(_probe("wat_renew", BEFORE_DUE), frozenset({"lapse_probe"}), checked=False)
    assert not branch.came and branch.failures
