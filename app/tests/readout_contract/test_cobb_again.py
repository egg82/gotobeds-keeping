"""The again-list readout (`sim/story/cobb/again.py`): per stage with an again-list, the showings of its scene and those
past the end of the list, counted on hand-built states with a known answer. Printed as one `sim.cobb_again` line per
run, never a failure."""
import logging
from dataclasses import replace

import pytest

from gotobeds_app.engine import Next, Slot, State
from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.story.cobb.report import print_cobb_again
from gotobeds_app.sim.run import Run

WORLD = shipped().world()
LAW = WORLD.content.assessor
assert LAW is not None
WEIGHS, NOTICE, SEAL = (next(s for s in LAW.stages if s.id == i) for i in ("weighs", "notice", "seal"))
assert all(s.again for s in LAW.stages)


def _state(*rows: tuple[str, str]) -> State:
    return State(seed=1, day=11, slot=Slot.AFTERNOON, hours_left=4, turn=0, results=rows)


def _show(readout: Readout, scene: str, times: int) -> None:
    before = _state()
    for _ in range(times):
        readout.cobb_again.record(before, replace(before, results=(*before.results, (scene, "seen"))), WORLD)


def test_showings_up_to_one_past_the_list_repeat_nothing_and_each_after_repeats_the_last_scene() -> None:
    readout = Readout()
    _show(readout, WEIGHS.scene, len(WEIGHS.again) + 3)
    _show(readout, SEAL.scene, len(SEAL.again) + 1)
    assert readout.cobb_again.shown == {"weighs": len(WEIGHS.again) + 3, "seal": len(SEAL.again) + 1}
    assert readout.cobb_again.repeated == {"weighs": 2, "seal": 0}


def test_a_row_that_is_not_a_showing_of_a_stage_counts_nothing() -> None:
    readout = Readout()
    before = _state()
    readout.record(before, replace(before, results=((WEIGHS.scene, "sundew"), ("wat_warns_cobb", "seen"))), WORLD, Next())
    assert not readout.cobb_again.shown


def test_the_line_names_each_stage_and_a_run_that_never_met_him_says_zero(caplog: pytest.LogCaptureFixture) -> None:
    readout = Readout()
    _show(readout, NOTICE.scene, len(NOTICE.again) + 2)
    met = Run(1, "p", 44, _state(), (), (), readout, 0)
    quiet = Run(2, "q", 44, _state(), (), (), Readout(), 0)
    with caplog.at_level(logging.INFO, logger="gotobeds.sim"):
        print_cobb_again(met, WORLD)
        print_cobb_again(quiet, WORLD)
    fields = [getattr(r, "fields") for r in caplog.records if r.getMessage() == "sim.cobb_again"]
    zero = {"weighs_shown": 0, "weighs_repeated": 0, "notice_shown": 0, "notice_repeated": 0, "seal_shown": 0, "seal_repeated": 0}
    assert fields == [{"seed": 1, "player": "p", **zero, "notice_shown": len(NOTICE.again) + 2, "notice_repeated": 1},
                      {"seed": 2, "player": "q", **zero}]
