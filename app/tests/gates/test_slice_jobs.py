"""CI's `sim-sweep`, `sim-floor` and `capture` each play a slice, one job apiece: each passes `--slice` the file it writes
from `changes`' `touched` (tools/touched.py), and `release` holds while the last completed nightly, which plays everything,
is not green (docs/engineering/simulator.md, "Simulator")."""
from pathlib import Path
from typing import Any

import yaml

CI = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml"
JOBS: dict[str, dict[str, Any]] = yaml.safe_load(CI.read_text())["jobs"]
SLICES = {"sim-sweep": "python -m gotobeds_app.sim --seeds 0 ", "sim-floor": "python -m gotobeds_app.sim --floor ",
          "capture": "python ../tools/check_capture.py "}


def slices(job: dict[str, Any], command: str) -> bool:
    runs = [s for s in job["steps"] if command in s.get("run", "")]
    return ("strategy" not in job and len(runs) == 1 and '--slice "$RUNNER_TEMP/touched.json"' in runs[0]["run"]
            and 'echo "$TOUCHED" > "$RUNNER_TEMP/touched.json"' in runs[0]["run"]
            and runs[0].get("env", {}).get("TOUCHED") == "${{ needs.changes.outputs.touched }}")


def test_each_slice_job_is_one_job_playing_the_slice_of_what_the_change_touched():
    for name, command in SLICES.items():
        assert slices(JOBS[name], command), name
    changes = JOBS["changes"]
    assert changes["outputs"]["touched"] == "${{ steps.touched.outputs.touched }}"
    assert any(s.get("id") == "touched" and "python3 tools/touched.py" in s["run"] for s in changes["steps"])


def test_a_sharded_or_whole_slice_job_goes_red():
    sweep = JOBS["sim-sweep"]
    assert not slices({**sweep, "strategy": {"matrix": {"shard": ["1/2", "2/2"]}}}, SLICES["sim-sweep"])
    whole = [{**s, "run": s["run"].replace(' --slice "$RUNNER_TEMP/touched.json"', "")} if "run" in s else s for s in sweep["steps"]]
    assert not slices({**sweep, "steps": whole}, SLICES["sim-sweep"])


def test_release_holds_while_the_last_nightly_is_not_green():
    release = JOBS["release"]
    hold = release["steps"][0]
    assert "gh run list --workflow nightly-sim.yml --branch main --status completed --limit 1" in hold["run"]
    assert '*" success "*) ;;' in hold["run"] and "exit 1" in hold["run"]
    assert release["permissions"]["actions"] == "read"
