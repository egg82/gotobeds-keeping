"""The runs every sweep leg once played whole (the pace runs, each policy's mark-density runs, the Assessor's targets) are
sharded like the steered ones: the shards play each once, and a scene that came in none of a shard's pace runs goes to its
`absent` list for `tools/check_sweep_summaries.py` instead of failing in the shard."""
import json
from collections.abc import Iterator
from pathlib import Path

import pytest

from gotobeds_app.content import Library
from gotobeds_app.sim import Run
from gotobeds_app.sim.run import Failure
from gotobeds_app.sim.branches.check import Branch
from gotobeds_app.sim.policies import Policy, variants

from gotobeds_app.services import shipped
from gotobeds_app.sim.scenes.assessor import Target, check_assessor, targets
from gotobeds_app.sim.story.marks import measure_density
from gotobeds_app.sim.story.pace import pace_failures, step_failures, step_scenes, years_failures, years_scenes
from gotobeds_app.sim.sweep.shard import Shard, fresh, recorded, use
from tests.sim_contract.lib import stood_at_the_step
from tests.sim_contract.policies.test_policies import PACE_DAY, POLICIES, YES

WORLD = shipped().world()


@pytest.fixture(autouse=True)
def whole_again() -> Iterator[None]:
    fresh()
    yield
    use(Shard())
    fresh()


def test_the_shards_pace_runs_together_are_the_unsharded_runs_once_each(monkeypatch: pytest.MonkeyPatch):
    planned: list[list[str]] = []

    def stop(library: Library, play: object, plays: list[tuple[Policy, str | None, int | None, int]], jobs: int) -> list[Run]:
        planned.append([f"{policy.name}:{aim}:{seed}" for policy, aim, _, seed in plays])
        return []

    monkeypatch.setattr("gotobeds_app.sim.story.pace.map_forked", stop)
    use(Shard())
    pace_failures(shipped(), (YES,), PACE_DAY, seeds=3)
    whole = sorted(planned.pop())
    for i in range(3):
        use(Shard(i, 3))
        pace_failures(shipped(), (YES,), PACE_DAY, seeds=3)
    assert len(whole) == 3 and sorted(p for shard in planned for p in shard) == whole


def test_the_shards_density_policies_together_are_every_policy_once(monkeypatch: pytest.MonkeyPatch):
    planned: list[list[tuple[Policy, str | None]]] = []

    def stop(library: Library, play: object, plays: list[tuple[Policy, str | None]], jobs: int) -> list[Run]:
        planned.append(plays)
        raise StopIteration

    monkeypatch.setattr("gotobeds_app.sim.story.marks.map_forked", stop)
    for i in range(4):
        use(Shard(i, 4))
        with pytest.raises(StopIteration):
            measure_density(shipped(), 1)
    names = [p.name for plays in planned for p, _ in plays]
    assert len(set(names)) == len(POLICIES) and all(n in POLICIES for n in names)
    assert len(names) == sum(len(variants(WORLD, p)) for p in POLICIES.values())


def test_the_shards_assessor_targets_are_every_target_once_and_a_held_scene_of_another_shard_is_not_stale(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    planned: list[list[str]] = []

    def stop(library: Library, pool: object, found: list[Target], width: int) -> list[Branch]:
        planned.append([t.stage for t in found])
        return []

    monkeypatch.setattr("gotobeds_app.sim.scenes.assessor._climbed", stop)
    every = [t.stage for t in targets(WORLD)]
    held = tmp_path / "held.json"
    held.write_text(json.dumps({"held": [{"beat": targets(WORLD)[0].scene, "issue": 1}]}))
    for i in range(3):
        use(Shard(i, 3))
        stale = [f.violation.detail for f in check_assessor(shipped(), held_file=held).failures]
        owns = every[0] in planned[-1]
        assert stale == ([f"{targets(WORLD)[0].scene} is held under #1 and is not checked"] if owns else [])
    assert sorted(s for stages in planned for s in stages) == sorted(every) and len(every) == 4


def test_a_shard_with_no_pace_runs_reports_every_scene_that_waits_on_the_step_and_the_years_as_absent():
    step: list[Failure] = []
    years: list[Failure] = []
    assert step_failures(WORLD, (), {}, step) == () and years_failures(WORLD, (), years) == ()
    assert [f.violation.detail.split()[0] for f in step] == list(step_scenes(WORLD))
    assert [f.violation.detail.split()[0] for f in years] == list(years_scenes(WORLD))
    assert len(step) > 3 and len(years) >= 3, "control: there are scenes to miss"


def test_a_shard_with_the_yes_run_reports_none_absent_and_a_held_scene_that_came_still_fails_there():
    pace_failures(shipped(), (YES,), 2, seeds=2)  # the shard plays its runs; the judging below reads a run that reached the step
    assert recorded()[1]
    runs = (stood_at_the_step(("ebba_post_0",)),)
    absent: list[Failure] = []
    assert step_failures(WORLD, runs, {"ebba_post_0": 405}, absent)[0].violation.detail == "ebba_post_0 is held under #405 and came"
    assert {f.violation.detail.split()[0] for f in absent} == set(step_scenes(WORLD)) - {"ebba_post_0"}
