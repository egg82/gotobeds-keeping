"""Per-test time gate, a plugin tests/conftest.py registers: a test whose setup, call and teardown together take more than
the ceiling of wall clock fails, so a slow test fails CI the day it appears (docs/engineering.md, "Structural gates").
Wall clock, all three phases, because that is what a person waits on; a wait (a sleep, a timeout) counts like work, so
give the code an injected clock or a tiny timeout. pytest.ini's `timeout` stays above the ceiling as the hang guard.

The ceiling is 4 s (Ostmere's, measured there). TEST_CEILING_S overrides it only for a deliberately slow run or this
gate's own test; never raise it to let a test through: speed the test up or split it."""
import os
from collections.abc import Generator

import pytest
from pluggy import Result

SPENT = pytest.StashKey[float]()


def ceiling() -> float:
    return float(os.environ.get("TEST_CEILING_S", "4.0"))


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(
    item: pytest.Item, call: pytest.CallInfo[None]
) -> Generator[None, Result[pytest.TestReport], None]:
    outcome = yield
    report = outcome.get_result()
    spent = item.stash.get(SPENT, 0.0) + call.duration
    item.stash[SPENT] = spent
    if report.when == "teardown" and report.passed and spent > ceiling():
        report.outcome = "failed"
        report.longrepr = (f"{item.nodeid} took {spent:.2f}s of wall clock with its setup and teardown, over the "
                           f"{ceiling()}s per-test ceiling (tests/time_gate.py): speed it up or split it")
