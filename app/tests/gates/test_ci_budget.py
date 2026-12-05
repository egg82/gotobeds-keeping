"""A pull request's CI stays inside its budget (docs/engineering/writing-code.md, "Scope and test budget"): the longest
chain of jobs a pull request waits on, each at its `timeout-minutes`, is at most BUDGET_MIN. Every job in ci.yml says
which set it is in, so a new job cannot join the pull-request path unseen; a timeout is the job's budget."""
from pathlib import Path
from typing import Any

import yaml

CI = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml"
BUDGET_MIN = 5
PULL_REQUEST = {"changes", "docs", "tests", "tests-cover", "pyright", "client", "render", "sim-sweep", "sim-floor", "capture", "app-image", "ci-ok"}
MAIN_ONLY = {"release"}
Jobs = dict[str, dict[str, Any]]
Chain = tuple[int, list[str]]
NONE: Chain = (0, [])


def jobs() -> Jobs:
    loaded: dict[str, Any] = yaml.safe_load(CI.read_text())
    return loaded["jobs"]


def needs(job: dict[str, Any]) -> list[str]:
    found = job.get("needs", [])
    return [found] if isinstance(found, str) else list(found)


def critical_path(all_jobs: Jobs, within: set[str]) -> Chain:
    """The longest chain of `within` jobs by timeout minutes. A job with no timeout is GitHub's default, 360."""
    def longest(name: str) -> Chain:
        before = max((longest(n) for n in needs(all_jobs[name]) if n in within), default=NONE)
        return before[0] + int(all_jobs[name].get("timeout-minutes", 360)), [*before[1], name]
    return max((longest(n) for n in within), default=NONE)


def test_every_job_is_in_a_set_and_the_pull_request_path_fits_its_budget():
    found = jobs()
    assert set(found) == PULL_REQUEST | MAIN_ONLY, f"classify the job here: {sorted(set(found) ^ (PULL_REQUEST | MAIN_ONLY))}"
    minutes, chain = critical_path(found, PULL_REQUEST)
    assert minutes <= BUDGET_MIN, f"a pull request waits {minutes} min on {' -> '.join(chain)}; the budget is {BUDGET_MIN}"


def test_ci_ok_waits_on_every_pull_request_job():
    assert set(needs(jobs()["ci-ok"])) == PULL_REQUEST - {"ci-ok"}


def test_the_check_sees_a_chain_over_budget_and_a_job_with_no_timeout():
    found = jobs()
    slow = {**found, "tests": {**found["tests"], "timeout-minutes": BUDGET_MIN}}
    assert critical_path(slow, PULL_REQUEST)[0] > BUDGET_MIN
    bare = {**found, "pyright": {"needs": "changes"}}
    assert critical_path(bare, PULL_REQUEST)[0] > BUDGET_MIN
