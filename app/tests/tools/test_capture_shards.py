"""The capture job's shards (tools/capture_sets.py SHARDS) cover every capture set exactly once, and a set that
belongs to no shard fails the check rather than going unchecked."""
import dataclasses
import json
import subprocess
import sys
from pathlib import Path

import pytest
from capture_sets import BY_HAND, SETS, SHARDS, TEST, CaptureSet, partition_problems, shard_sets, uncaptured

TOOLS = Path(__file__).resolve().parents[3] / "tools"
PLANTED = CaptureSet("planted", "engine", 1, False)


def test_every_set_is_in_exactly_one_shard():
    assert len(SETS) > 1 and len(SHARDS) > 1
    assert partition_problems(SETS, SHARDS) == []
    legs = [shard_sets(SETS, SHARDS, k, len(SHARDS)) for k in range(1, len(SHARDS) + 1)]
    assert all(legs)
    ran = [c.name for leg in legs for c in leg]
    assert sorted(ran) == sorted(c.name for c in SETS)


def test_a_set_in_no_shard_is_named():
    assert partition_problems((*SETS, PLANTED), SHARDS) == ["planted: in no shard"]
    with pytest.raises(ValueError, match="planted: in no shard"):
        shard_sets((*SETS, PLANTED), SHARDS, 1, len(SHARDS))


def test_a_set_in_two_shards_or_a_stray_name_is_named():
    first = SHARDS[0][0]
    assert partition_problems(SETS, (*SHARDS, (first,))) == [f"{first}: in 2 shards"]
    assert partition_problems(SETS, (*SHARDS, ("nothing",))) == ["nothing: named in a shard but no capture set"]
    assert partition_problems((*SETS, dataclasses.replace(SETS[0])), SHARDS) == [f"{SETS[0].name}: two capture sets of that name"]


def test_a_shard_count_that_is_not_the_shards_is_refused():
    with pytest.raises(ValueError, match="has"):
        shard_sets(SETS, SHARDS, 1, len(SHARDS) + 1)


def test_the_script_refuses_a_shard_count_that_is_not_the_shards():
    run = subprocess.run([sys.executable, str(TOOLS / "check_capture.py"), "--shard", f"1/{len(SHARDS) + 1}"],
                         capture_output=True, text=True, env={"GOTOBEDS_TEST_PG": "unused", "PATH": ""})
    assert run.returncode == 1 and "SHARDS in tools/capture_sets.py" in run.stdout


def test_the_orphan_check_can_fire(tmp_path: Path):
    committed = {str(p.relative_to(TEST)) for p in TEST.rglob("*.json")}
    assert committed - BY_HAND.keys()
    assert uncaptured(committed - BY_HAND.keys()) == []
    assert uncaptured(set()) == sorted(committed - BY_HAND.keys())
    seen = tmp_path / "seen.json"
    seen.write_text(json.dumps(sorted(committed)))
    ok = [sys.executable, str(TOOLS / "check_capture_orphans.py")]
    assert subprocess.run([*ok, *[str(seen)] * len(SHARDS)], capture_output=True).returncode == 0
    dropped = sorted(committed - BY_HAND.keys())[0]
    seen.write_text(json.dumps(sorted(committed - {dropped})))
    run = subprocess.run([*ok, *[str(seen)] * len(SHARDS)], capture_output=True, text=True)
    assert run.returncode == 1 and dropped in run.stdout
