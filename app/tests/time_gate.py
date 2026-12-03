"""Per-test time gate, a plugin tests/conftest.py registers: a test whose setup, call and teardown together take more than
the ceiling of wall clock fails, so a slow test fails CI the day it appears (docs/engineering.md, "Structural gates").
Wall clock, all three phases, because that is what a person waits on; a wait (a sleep, a timeout) counts like work, so
give the code an injected clock or a tiny timeout. pytest.ini's `timeout` stays above the ceiling as the hang guard.

A passing test over the ceiling is run once more and fails only if it is over again: a shared runner's slow moment is not
a slow test, and one that is slow every time is. The second run counts, whichever way it falls.

The ceiling is 4 s (Ostmere's, measured there). TEST_CEILING_S overrides it only for a deliberately slow run or this
gate's own test; never raise it to let a test through: speed the test up or split it."""
import os

import pytest
from _pytest.runner import runtestprotocol


def ceiling() -> float:
    return float(os.environ.get("TEST_CEILING_S", "4.0"))


def spent(reports: list[pytest.TestReport]) -> float:
    return sum(r.duration for r in reports)


def over(reports: list[pytest.TestReport]) -> bool:
    return all(r.passed for r in reports) and spent(reports) > ceiling()


def pytest_runtest_protocol(item: pytest.Item, nextitem: pytest.Item | None) -> bool:
    item.ihook.pytest_runtest_logstart(nodeid=item.nodeid, location=item.location)
    reports = runtestprotocol(item, nextitem=nextitem, log=False)
    if over(reports):
        reports = runtestprotocol(item, nextitem=nextitem, log=False)
    if over(reports):
        teardown = reports[-1]
        teardown.outcome = "failed"
        teardown.longrepr = (f"{item.nodeid} took {spent(reports):.2f}s of wall clock with its setup and teardown, on "
                             f"two runs, over the {ceiling()}s per-test ceiling (tests/time_gate.py): speed it up or split it")
    for report in reports:
        item.ihook.pytest_runtest_logreport(report=report)
    item.ihook.pytest_runtest_logfinish(nodeid=item.nodeid, location=item.location)
    return True
