"""The again-list readout (`sim/story/cobb/again.py`): per stage with an again-list, the showings of its scene and those
past the end of the list, counted on hand-built states with a known answer. Printed as one `sim.cobb_again` line per
run, never a failure."""
from dataclasses import replace


from gotobeds_app.engine import Next, Slot, State
from gotobeds_app.services import shipped
from gotobeds_app.sim.readout import Readout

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
