"""The reach legs' summaries (tools/check_reach_summaries.py) are judged once over every shard: a floor above the summed share
fails though each leg alone is above or below it, and a split that is not whole fails."""
import json
from pathlib import Path

from gotobeds_app.sim.policies.reach_floor import floor_failures
from gotobeds_app.sim.sweep.reach_summary import Leg, problems, read, total, write
from gotobeds_app.sim.sweep.shard import Shard

ROW = "careful:everyone_else"


def leg(index: int, reached: int, runs: int, seeds: int = 10, count: int = 2, said: frozenset[str] = frozenset()) -> Leg:
    return Leg(f"{index}/{count}", seeds, {ROW: (reached, runs)}, said)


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
    write(path, Shard(1, 4), 100, {ROW: (3, 12)}, frozenset({"b", "a"}))
    assert read(path.read_text()) == Leg("2/4", 100, {ROW: (3, 12)}, frozenset({"a", "b"}))
    assert json.loads(path.read_text())["said"] == ["a", "b"]
