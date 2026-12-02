"""The Assessor's check (`sim/scenes/assessor.py`) goes red on a stage scene the work-hard schedule can't bring, stays
quiet once it can, and a held line that comes, or is no longer checked, goes red too."""

from dataclasses import replace
from functools import partial

import pytest

from gotobeds_app.content import Library
from gotobeds_app.sim import play
from gotobeds_app.sim.scenes import assessor
from gotobeds_app.sim.scenes.assessor import WARNING, Target, climb, targets
from gotobeds_app.sim.scenes.held import judged
from gotobeds_app.sim.scenes.workings import naming, working_aims
from gotobeds_app.sim.violation import BRANCH_REACHABLE
from tests.sim_contract.lib import library

WEIGHS = Target("cobb_weighs", "weighs", 2, (25,))
"""Cobb's first stage on his visit of day 25: two readings stuck by then needs workings in the nights of days 6 to 19,
and the only forbidden work owed in them is Wat's renewal, due on day 13."""


@pytest.fixture(autouse=True)
def unchecked(monkeypatch: pytest.MonkeyPatch) -> None:
    """The branches' runs are read here, not their invariants, which the sweep checks (`sim-sweep`)."""
    monkeypatch.setattr(assessor, "play", partial(play, checked=False))


def _first_stage_at_one() -> Library:
    """The shipped content with Cobb's first stage needing one stuck reading, not two."""
    lib = library()
    law = lib.content.assessor
    assert law is not None
    stages = (replace(law.stages[0], level=1), *law.stages[1:])
    return replace(lib, content=replace(lib.content, assessor=replace(law, stages=stages)))


def test_a_stage_the_schedule_cannot_bring_goes_red():
    branch = climb(library(), WEIGHS)
    assert not branch.came
    failures = judged((branch,), {}, "assessor")
    assert [(f.violation.invariant, f.violation.detail) for f in failures] == [
        (BRANCH_REACHABLE, "cobb_weighs did not come with Cobb's ladder at weighs")]
    assert judged((branch,), {"cobb_weighs": 1}, "assessor") == ()


def test_a_stage_the_schedule_brings_comes_and_its_held_line_goes_stale():
    branch = climb(_first_stage_at_one(), replace(WEIGHS, level=1))
    assert branch.came and branch.run.player == "assessor:weighs:25"
    assert judged((branch,), {}, "assessor") == ()
    stale = judged((branch,), {"cobb_weighs": 1, "cobb_gone": 2}, "assessor")
    assert [f.violation.detail for f in stale] == ["cobb_weighs is held under #1 and came",
                                                   "cobb_gone is held under #2 and is not checked"]


def test_every_stage_and_the_warning_is_a_target_on_a_day_its_scene_can_ride():
    world = library().world()
    law = world.content.assessor
    assert law is not None
    found = targets(world)
    played = {d.day for d in world.content.days.played}
    assert [t.scene for t in found] == [*(s.scene for s in law.stages), law.warning]
    assert all(t.visits and set(t.visits) <= played for t in found if t.stage != WARNING)
    warning = found[-1]
    assert warning.visits and all(v - 1 in played for v in warning.visits) and warning.ahead


def test_the_schedule_takes_forbidden_work_and_writes_no_name():
    world = library().world()
    aims, names = working_aims(world), naming(world)
    visits = {v.id: v for v in world.content.visits}
    assert names and aims
    assert not any((v, o) in names for v, o in aims.items())
    worked = [v for v, o in aims.items() if o in visits[v].on_outcome and visits[v].on_outcome[o].works is not None]
    assert "bryony_keep_gran" in worked  # a keeping she asks for, which writes no name
