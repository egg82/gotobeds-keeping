"""CI's `sim-sweep` legs are the shards of one split: every I/N for a single N, so each steered run is played in one leg, and
each leg passes `--shard` its matrix value and writes its summary, which `ci-ok` checks (tools/check_sweep_summaries.py)."""
from pathlib import Path

import yaml

CI = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml"


def shards(found: list[str]) -> bool:
    parts = [tuple(int(x) for x in s.split("/")) for s in found]
    return bool(parts) and len({n for _, n in parts}) == 1 and sorted(i for i, _ in parts) == list(range(1, parts[0][1] + 1))


def test_the_sweep_legs_are_every_shard_of_one_split_and_each_runs_its_own():
    job = yaml.safe_load(CI.read_text())["jobs"]["sim-sweep"]
    assert shards(job["strategy"]["matrix"]["shard"])
    assert any("--shard ${{ matrix.shard }} --summary" in step.get("run", "") for step in job["steps"])
    assert any(step.get("with", {}).get("name", "").startswith("sweep-summary-") for step in job["steps"])


def test_the_floor_legs_are_every_shard_of_one_split_and_each_runs_its_own():
    job = yaml.safe_load(CI.read_text())["jobs"]["sim-floor"]
    assert shards(job["strategy"]["matrix"]["shard"])
    assert any("--floor" in step.get("run", "") and "--shard ${{ matrix.shard }} --summary" in step["run"] for step in job["steps"])
    assert any(step.get("with", {}).get("name", "").startswith("floor-summary-") for step in job["steps"])


def test_ci_ok_checks_every_legs_summary():
    steps = yaml.safe_load(CI.read_text())["jobs"]["ci-ok"]["steps"]
    assert any(s.get("with", {}).get("pattern") == "sweep-summary-*" for s in steps)
    assert any("check_sweep_summaries.py" in s.get("run", "") and "summaries/*/summary.json" in s["run"] for s in steps)


def test_a_missing_a_repeated_and_a_mixed_split_go_red():
    assert shards(["1/2", "2/2"]) and shards(["1/1"])
    assert not shards(["1/2"]) and not shards(["1/2", "1/2"]) and not shards(["1/2", "2/3"]) and not shards([])


def test_ci_ok_checks_every_floor_legs_summary():
    steps = yaml.safe_load(CI.read_text())["jobs"]["ci-ok"]["steps"]
    assert any(s.get("with", {}).get("pattern") == "floor-summary-*" for s in steps)
    assert any("check_sweep_summaries.py" in s.get("run", "") and "floor-summaries/*/summary.json" in s["run"] for s in steps)
