"""The reach legs' summaries (tools/check_reach_summaries.py) are judged once over every shard: a floor above the summed share
fails though each leg alone is above or below it, and a split that is not whole fails."""
import json
from pathlib import Path

import pytest

from gotobeds_app import logs

from gotobeds_app.sim.branches.reached import CONTENT_REACHED
from gotobeds_app.sim.policies.reach_floor import floor_failures
from gotobeds_app.sim.run import Failure
from gotobeds_app.sim.scenes.judged_closes import JudgedCloses
from gotobeds_app.sim.sweep import reach_summary
from gotobeds_app.sim.sweep.reach_summary import Leg, judge, problems, read, total, total_exempt, total_shown, write
from gotobeds_app.sim.sweep.shard import Shard
from gotobeds_app.engine import World
from gotobeds_app.sim.violation import Violation
from tests.sim_contract.lib import library

ROW = "careful:everyone_else"


def leg(index: int, reached: int, runs: int, seeds: int = 10, count: int = 2, said: frozenset[str] = frozenset(),
        shown: dict[str, int] | None = None) -> Leg:
    return Leg(f"{index}/{count}", seeds, {ROW: (reached, runs)}, said, shown or {})


def test_the_legs_counts_add_up_and_a_planted_floor_above_their_share_fails():
    legs = [leg(1, 2, 5), leg(2, 6, 5)]
    assert problems(legs) == [] and total(legs) == {ROW: (8, 10)}
    assert floor_failures(total(legs), 10, (10, {ROW: 80.0})) == []
    planted = floor_failures(total(legs), 10, (10, {ROW: 80.1}))
    assert len(planted) == 1 and "reaches its ending in 80.0 percent of 10 runs, below its floor of 80.1" in planted[0].violation.detail


def test_a_missing_or_mixed_split_and_legs_of_other_seeds_each_fail():
    assert problems([leg(1, 1, 5)]) == ["shards ['1/2'] are not every shard of one split"]
    assert problems([leg(1, 1, 5, count=2), leg(2, 1, 5, count=3)]) != []
    assert problems([leg(1, 1, 5), leg(2, 1, 5, seeds=11)]) == ["the shards played different seed counts"]
    assert problems([]) != []


def test_a_summary_written_reads_back_the_same(tmp_path: Path):
    path = tmp_path / "summary.json"
    write(path, Shard(1, 4), 100, {ROW: (3, 12)}, frozenset({"b", "a"}), {"close": 2})
    assert read(path.read_text()) == Leg("2/4", 100, {ROW: (3, 12)}, frozenset({"a", "b"}), {"close": 2})
    assert json.loads(path.read_text())["said"] == ["a", "b"]


@pytest.mark.parametrize(("seeds", "violations", "checked"), [(1, 0, "false"), (100, 1, "true")])
def test_combined_reach_holds_are_judged_only_at_the_floors_seed_count(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, seeds: int, violations: int, checked: str):
    """A planted hold no run says fails when the legs' sweep is the floor's 100 seeds and is not judged, with the readout
    saying so, at any other."""
    def planted(world: World, said: frozenset[str], sweep: str) -> tuple[Failure, ...]:
        return (Failure(0, "reached", Violation(CONTENT_REACHED, "planted reach hold, said in no run"), ()),)

    def no_floor(rows: dict[str, tuple[int, int]], seeds: int, floor: tuple[int, dict[str, float]]) -> list[Failure]:
        return []

    def none_stale(world: World, said: frozenset[str]) -> tuple[Failure, ...]:
        return ()

    monkeypatch.setattr(reach_summary, "floor_failures", no_floor)
    monkeypatch.setattr(reach_summary, "check_news_lines", planted)
    monkeypatch.setattr(reach_summary, "check_held_lines", none_stale)
    monkeypatch.setattr(reach_summary, "load_judged_closes", lambda: JudgedCloses(100, {}, frozenset()))
    logs.setup()
    legs = [leg(1, 2, 5, seeds=seeds), leg(2, 6, 5, seeds=seeds)]
    assert len(judge(library().world(), legs[0].seeds, total(legs), frozenset(), {})) == violations
    assert f"event=sim.reach_holds seeds={seeds} floor_seeds=100 checked={checked} violations={violations}" in capsys.readouterr().out


def test_the_forks_each_policy_forgave_are_written_read_back_and_summed_over_the_shards(tmp_path: Path, capsys: pytest.CaptureFixture[str]):
    path = tmp_path / "summary.json"
    write(path, Shard(0, 2), 100, {ROW: (3, 12)}, frozenset(), {}, {ROW: 2, "careful": 0})
    first = read(path.read_text())
    assert first.exempt == {ROW: 2, "careful": 0}
    legs = [first, Leg("2/2", 100, {ROW: (1, 12)}, frozenset(), {}, {ROW: 1})]
    assert total_exempt(legs) == {"careful": 0, ROW: 3}
    logs.setup()
    judge(library().world(), 7, total(legs), frozenset(), {}, total_exempt(legs))
    out = capsys.readouterr().out
    assert f"event=sim.reach_exempt policy={ROW} forks_forgiven=3" in out and "event=sim.reach_exempt policy=careful forks_forgiven=0" in out


def test_a_close_scene_one_leg_shows_is_quiet_and_one_no_leg_shows_fails_the_combine(
        capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch):
    def no_floor(rows: dict[str, tuple[int, int]], seeds: int, floor: tuple[int, dict[str, float]]) -> list[Failure]:
        return []

    monkeypatch.setattr(reach_summary, "floor_failures", no_floor)
    monkeypatch.setattr(reach_summary, "load_judged_closes", lambda: JudgedCloses(10, {"one_leg": 11, "both": 40, "planted": 12}, frozenset()))
    logs.setup()
    legs = [leg(1, 2, 5, shown={"both": 3}), leg(2, 6, 5, shown={"both": 1, "one_leg": 1})]
    assert total_shown(legs) == {"both": 4, "one_leg": 1}
    found = judge(library().world(), 10, total(legs), frozenset(), total_shown(legs))
    assert [f.violation.detail for f in found if f.violation.detail.startswith(("one_leg", "both", "planted"))] == [
        "planted came in no run of the sweep; 12 runs showed it when it was listed"]
    assert "event=sim.reach_closes seeds=10 list_seeds=10 checked=true scenes=3 fewest=0 violations=1" in capsys.readouterr().out
