"""The Assessor's check (`sim/scenes/assessor.py`) goes red on a stage scene the work-hard schedule can't bring, stays
quiet once it can, and a held line that comes, or is no longer checked, goes red too."""

from dataclasses import replace
import pytest

from gotobeds_app.api.views.assessor import assessor_view
from gotobeds_app.content import Library
from gotobeds_app.engine import calls, eve_of
from gotobeds_app.engine.marsh.hold import readings
from gotobeds_app.sim import Run, play
from gotobeds_app.sim.players import Player
from gotobeds_app.sim.run import MAX_STEPS
from gotobeds_app.sim.policies import load_policies
from gotobeds_app.sim.scenes import assessor
from gotobeds_app.sim.scenes.assessor import SEED, WARNING, Target, climb, targets
from gotobeds_app.sim.scenes.held import judged
from gotobeds_app.sim.scenes.workings import naming, paced, working_aims
from gotobeds_app.sim.violation import BRANCH_REACHABLE
from tests.sim_contract.lib import library

SEALS = Target("cobb_seals", "seal", 3, ((25, 26),))
"""Cobb's top stage on his visit of day 25: three readings stuck by then needs workings in the nights of days 1 to 19,
and the only forbidden work owed in them is Wat's renewal, due on day 13."""
WEIGHS = Target("cobb_weighs", "weighs", 1, ((25, 26),))
"""Cobb's first stage on his visit of day 25, which one reading stuck brings."""


@pytest.fixture(autouse=True)
def unchecked(monkeypatch: pytest.MonkeyPatch) -> None:
    """The branches' runs are read here, not their invariants, which the sweep checks (the nightly's `simulate`)."""
    def unchecked_play(lib: Library, seed: int, player: str, day: int, max_steps: int = MAX_STEPS,
                       using: Player | None = None, checked: bool | range = True, forks: bool = False) -> Run:
        return play(lib, seed, player, day, max_steps, using, False, forks)  # the search plays a found run again checked: that play is skipped too

    monkeypatch.setattr(assessor, "play", unchecked_play)


def test_a_stage_the_schedule_cannot_bring_goes_red():
    branch = climb(library(), SEALS)
    assert not branch.came
    failures = judged((branch,), {}, "assessor")
    assert [(f.violation.invariant, f.violation.detail) for f in failures] == [
        (BRANCH_REACHABLE, "cobb_seals did not come with Cobb's ladder at seal")]
    assert judged((branch,), {"cobb_seals": 1}, "assessor") == ()


def test_a_stage_the_schedule_brings_comes_and_its_held_line_goes_stale():
    branch = climb(library(), WEIGHS)
    assert branch.came and branch.run.player == "assessor:weighs:25"
    assert judged((branch,), {}, "assessor") == ()
    stale = judged((branch,), {"cobb_weighs": 1, "cobb_gone": 2}, "assessor")
    assert [f.violation.detail for f in stale] == ["cobb_weighs is held under #1 and came",
                                                   "cobb_gone is held under #2 and is not checked"]


def test_the_notice_on_thursday_60_is_warned_of_on_the_last_played_day_before_it_and_told_on_the_day():
    world = library().world()
    warning = replace(targets(world)[-1], visits=((67, 67),))
    branch = climb(library(), warning)
    acted = {c.day: c.stage.id for c in calls(branch.run.state, world) if c.stage is not None}
    assert branch.came and acted.get(60) == "notice" and not any(s != "weighs" for d, s in acted.items() if d != 60)
    seen = [b for b, x in branch.run.state.results if b in ("wat_warns_cobb", "cobb_notice") and x == "seen"]
    assert seen == ["wat_warns_cobb", "cobb_notice"], "warned of on the last played day before, told on Thursday 60 itself"


def test_the_notice_run_to_thursday_32_brings_the_notice():
    notice = next(t for t in targets(library().world()) if t.stage == "notice")
    assert climb(library(), replace(notice, visits=((32, 38),))).came


def test_the_notice_on_thursday_32_is_on_the_day_strip_of_the_last_played_day_before_it():
    """The sweep's notice run: once Saturday 27's chalk is up, the played days before Thursday 32 know what he brings."""
    world = library().world()
    eve = max(d.day for d in world.content.days.played if d.day < 32)
    run = play(library(), SEED, "assessor:notice:32", eve, using=paced(tuple(working_aims(world).items()), 2, 32))
    view = assessor_view(run.state, world)
    assert run.state.day == eve and view is not None and view.next_visit is not None
    assert (view.next_visit.on.day, view.next_visit.known, view.next_visit.stage) == (32, True, "notice")


def test_every_stage_is_a_target_on_each_visit_and_the_warning_on_each_visit_with_a_played_day_before_it():
    world = library().world()
    law = world.content.assessor
    assert law is not None
    found = targets(world)
    played = sorted(d.day for d in world.content.days.played)
    assert [t.scene for t in found] == [*(s.scene for s in law.stages), law.warning]
    told = {v: v + 1 for v, _ in found[0].visits}
    assert 60 in told and told[60] == 61, "Thursday 60 is told on the day, so a run plays to the day after"
    assert all(t.visits and dict(t.visits) == told for t in found if t.stage != WARNING)
    warning = found[-1]
    assert warning.visits and all(any(eve_of(world, d, v) for d in played) and day == v for v, day in warning.visits) and warning.ahead
    assert warning.level == law.warning_from == 2, "Wat warns of the notice and the seal, not the weighing"


def test_the_schedule_takes_forbidden_work_and_writes_no_name():
    world = library().world()
    aims, names = working_aims(world), naming(world)
    visits = {v.id: v for v in world.content.visits}
    assert names and aims
    assert not any((v, o) in names for v, o in aims.items())
    worked = [v for v, o in aims.items() if o in visits[v].on_outcome and visits[v].on_outcome[o].works is not None]
    assert "bryony_keep_gran" in worked  # a keeping she asks for, which writes no name


def test_the_policy_naming_a_stage_hands_its_choices_to_that_stage_s_target():
    world = library().world()
    law = world.content.assessor
    assert law is not None
    named = {p.stage: p.chooses for p in load_policies() if p.stage is not None}
    assert named.get("seal") and set(named) <= {s.id for s in law.stages}
    assert {t.stage: t.ahead for t in targets(world) if t.stage in named} == named


@pytest.mark.parametrize("told_tom,stuck", [(True, [76, 83, 90]), (False, [83, 90])])
def test_the_seal_comes_on_thursday_95_only_once_bryony_s_name_is_on_the_list_before_her_cottage_is_kept(
        told_tom: bool, stuck: list[int]):
    """The cottage keeping's week holds the day her name would be written (75), unless the policy that names the seal
    had her refuse Tom herself (written on 54); then it, Wilf's forgetting and her own keeping stick 76, 83 and 90."""
    world = library().world()
    seal = next(t for t in targets(world) if t.stage == "seal")
    ahead = tuple(a for a in seal.ahead if told_tom or a[0] != "bryony_tom_cough")
    run = assessor.toward(library(), (replace(seal, visits=((95, 121),), ahead=ahead), 0, False))  # one run, not climb's two
    every = readings(run.state, world)
    assert every is not None and [r.day for r in every if r.stuck and 69 < r.day <= 90] == stuck
    assert ("cobb_seals" in dict(run.state.results)) == told_tom
