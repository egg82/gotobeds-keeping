"""A pull request's CI stays inside its budget (docs/engineering/writing-code.md, "Scope and test budget"): the longest
chain of jobs a pull request waits on, each at its `timeout-minutes`, is at most BUDGET_MIN, and the pull-request jobs,
each matrix leg counted, are at most PULL_REQUEST_JOBS, a held count that only shrinks. Every job in ci.yml says which
set it is in, so a new job cannot join the pull-request path unseen; a timeout is the job's budget."""
from math import prod
from pathlib import Path
from typing import Any, cast

import pytest
import yaml

CI = Path(__file__).resolve().parents[3] / ".github" / "workflows" / "ci.yml"
BUDGET_MIN = 5
PULL_REQUEST_JOBS = 22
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


def legs(job: dict[str, Any]) -> int:
    """How many runs a job is: the product of its matrix's lists, 1 with no matrix. A matrix this cannot count (an
    `include`, an `exclude`, a value from an expression) is a `ValueError`, never a guess."""
    matrix: Any = job.get("strategy", {}).get("matrix", {})
    named: dict[str, Any] = cast(dict[str, Any], matrix) if isinstance(matrix, dict) else {}  # yaml mapping -- isinstance narrows only to dict[Unknown]
    lists: list[Any] = [] if {"include", "exclude"} & named.keys() else list(named.values())
    if not lists and matrix != {} or not all(
        isinstance(v, list) and len(cast(list[Any], v))  # yaml list -- isinstance narrows only to list[Unknown]
        for v in lists
    ):
        raise ValueError(f"a matrix this check cannot count: {matrix!r}")
    return prod(len(v) for v in lists)


def pull_request_jobs(all_jobs: Jobs) -> int:
    return sum(legs(all_jobs[name]) for name in PULL_REQUEST)


def test_the_pull_request_jobs_are_held_at_their_count():
    count = pull_request_jobs(jobs())
    assert count <= PULL_REQUEST_JOBS, (f"{count} pull-request jobs, matrix legs counted, over the held {PULL_REQUEST_JOBS}: "
                                        "pay for a new job or leg by cutting one, never by raising the count")
    assert count >= PULL_REQUEST_JOBS, f"{count} pull-request jobs: lower PULL_REQUEST_JOBS to {count}"


def test_the_job_count_sees_a_planted_leg_and_refuses_a_matrix_it_cannot_count():
    found = jobs()
    tests = found["tests"]
    shards = tests["strategy"]["matrix"]["shard"]
    planted = {**found, "tests": {**tests, "strategy": {**tests["strategy"], "matrix": {"shard": [*shards, "planted"]}}}}
    assert pull_request_jobs(planted) == pull_request_jobs(found) + 1 > PULL_REQUEST_JOBS
    assert legs({"strategy": {"matrix": {"a": [1, 2], "b": [1, 2, 3]}}}) == 6 and legs({}) == 1
    unreadable: list[Any] = [{"shard": [1], "include": [{"shard": 2}]}, "${{ fromJSON(needs.plan.outputs.legs) }}", {"shard": []}]
    for matrix in unreadable:
        with pytest.raises(ValueError, match="cannot count"):
            legs({"strategy": {"matrix": matrix}})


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
