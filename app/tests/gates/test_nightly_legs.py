"""The nightly's `simulate`, `reach`, `aims`, `imperfect` and `endings` legs are every shard of one split, each plays its own with `--shard` and writes its
summary, and a check job reads them together (tools/check_sweep_summaries.py, tools/check_reach_summaries.py). Its `tests` job sets
GOTOBEDS_NIGHTLY and runs the whole suite, so the cases a pull request leaves out (`nightly`-marked, app/tests/nightly.py) run there."""
from pathlib import Path

import pytest
import yaml

from gotobeds_app.sim.policies.reach_floor import load_reach_floor

NIGHTLY = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "nightly-sim.yml"
JOBS = yaml.safe_load(NIGHTLY.read_text())["jobs"]


def shards(found: list[str]) -> bool:
    parts = [tuple(int(x) for x in s.split("/")) for s in found]
    return bool(parts) and len({n for _, n in parts}) == 1 and sorted(i for i, _ in parts) == list(range(1, parts[0][1] + 1))


def test_each_sweep_job_is_every_shard_of_one_split_and_runs_its_own():
    for name, flag in (("simulate", ""), ("reach", "--reach "), ("aims", "--aims "), ("imperfect", "--imperfect "), ("endings", "--endings ")):
        job = JOBS[name]
        assert shards(job["strategy"]["matrix"]["shard"]) and job["timeout-minutes"] == 30
        assert any(f"gotobeds_app.sim {flag}--" in step.get("run", "") and "--shard ${{ matrix.shard }} --summary" in step["run"]
                   for step in job["steps"])
        assert any(step.get("with", {}).get("name", "").startswith(f"{name}-summary-") for step in job["steps"])


def test_a_check_job_reads_every_legs_summary_and_the_report_waits_on_it():
    for name, tool in (("simulate", "check_sweep_summaries.py"), ("reach", "check_reach_summaries.py"), ("aims", "check_reach_summaries.py"),
                       ("imperfect", "check_sweep_summaries.py"), ("endings", "check_sweep_summaries.py")):
        check = JOBS[f"{name}-check"]
        assert check["needs"] == name
        assert any(s.get("with", {}).get("pattern") == f"{name}-summary-*" for s in check["steps"])
        assert any(tool in s.get("run", "") and "summaries/*/summary.json" in s["run"] for s in check["steps"])
        assert {name, f"{name}-check"} <= set(JOBS["report"]["needs"])


def test_the_aims_legs_play_the_floors_seeds_and_their_check_runs_whatever_became_of_them():
    """Over any other count the floors go unchecked, and a check skipped with its legs would judge nothing."""
    sweep = next(s["run"] for s in JOBS["aims"]["steps"] if "gotobeds_app.sim" in s.get("run", ""))
    assert f"--aims --seeds {load_reach_floor()[0]} " in sweep
    assert JOBS["aims-check"]["if"] == "${{ always() }}"


def test_a_missing_a_repeated_and_a_mixed_split_go_red():
    assert shards(["1/2", "2/2"]) and not shards(["1/2"]) and not shards(["1/2", "1/2"]) and not shards(["1/2", "2/3"])


CASES = '''
import pytest

def test_each_pull_request():
    pass

@pytest.mark.parametrize("n", [1, pytest.param(2, marks=pytest.mark.nightly)])
def test_one_case_a_night(n):
    pass
'''


def test_the_nightly_tests_job_sets_the_flag_and_runs_the_whole_suite():
    job = yaml.safe_load(NIGHTLY.read_text())["jobs"]["tests"]
    assert job["env"]["GOTOBEDS_NIGHTLY"] == "1"
    assert any(step.get("run", "").rstrip().endswith(" tests") and "pytest" in step["run"] for step in job["steps"])


def test_a_nightly_case_is_left_out_without_the_flag_and_run_with_it(pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch):
    pytester.makepyfile(CASES)
    monkeypatch.delenv("GOTOBEDS_NIGHTLY", raising=False)
    left = pytester.runpytest_inprocess("-p", "tests.nightly", "-p", "no:cacheprovider")
    left.assert_outcomes(passed=2, deselected=1)
    monkeypatch.setenv("GOTOBEDS_NIGHTLY", "1")
    every = pytester.runpytest_inprocess("-p", "tests.nightly", "-p", "no:cacheprovider")
    every.assert_outcomes(passed=3)
