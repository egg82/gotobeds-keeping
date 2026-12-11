"""The sweep legs' summaries (tools/check_sweep_summaries.py) hold that the shards play every steered run once, and a
visit or case no shard's runs reached fails while one another shard reached does not."""
import json
import subprocess
import sys
from pathlib import Path

from check_sweep_summaries import Leg, problems

TOOL = Path(__file__).resolve().parents[3] / "tools" / "check_sweep_summaries.py"
RUNS = ["1:branch:a:x", "1:branch:b:y", "1:name:c:z", "1:term:d:w"]


def leg(index: int, owned: list[str], absent: list[str], count: int = 2, runs: list[str] = RUNS) -> Leg:
    return Leg(f"{index}/{count}", runs, owned, absent)


GOOD = [leg(1, RUNS[:2], ["v1 came in no steered run", "v2 came in no steered run"]), leg(2, RUNS[2:], ["v2 came in no steered run"])]


def test_shards_that_play_every_run_once_and_whose_reach_adds_up_are_quiet():
    assert problems(GOOD) == ["v2 came in no steered run"]
    assert problems([leg(1, RUNS[:2], ["v1 came in no steered run"]), leg(2, RUNS[2:], ["v2 came in no steered run"])]) == []


def test_a_run_no_shard_played_one_two_played_and_a_missing_or_mixed_split_each_fail():
    assert problems([leg(1, RUNS[:2], []), leg(2, RUNS[2:3], [])]) == ["1:term:d:w: played 0 times for 1 runs"]
    assert problems([leg(1, RUNS[:2], []), leg(2, RUNS[1:], [])]) == ["1:branch:b:y: played 2 times for 1 runs"]
    assert problems([leg(1, RUNS[:2], []), leg(2, RUNS[2:], [], runs=RUNS[:3])]) == ["the shards do not agree on the steered runs, or there are none"]
    assert problems([leg(1, RUNS, [], count=2)]) == ["shards ['1/2'] are not every shard of one split"]
    assert problems([leg(1, RUNS[:2], []), leg(2, RUNS[2:], [], count=3)]) == ["shards ['1/2', '2/3'] are not every shard of one split"]
    assert problems([leg(1, [], [], runs=[], count=1)]) == ["the shards do not agree on the steered runs, or there are none"]


def test_the_tool_exits_red_on_a_failure_every_shard_reports_and_on_no_files(tmp_path: Path):
    paths: list[Path] = []
    for i, summary in enumerate(GOOD):
        paths.append(tmp_path / f"{i}.json")
        paths[-1].write_text(json.dumps(summary.__dict__))
    red = subprocess.run([sys.executable, str(TOOL), *map(str, paths)], capture_output=True, text=True)
    assert red.returncode == 1 and "v2 came in no steered run" in red.stdout and "v1" not in red.stdout
    assert subprocess.run([sys.executable, str(TOOL)], capture_output=True).returncode == 1
    paths[1].write_text(json.dumps({**GOOD[1].__dict__, "absent": []}))
    assert subprocess.run([sys.executable, str(TOOL), *map(str, paths)], capture_output=True).returncode == 0
