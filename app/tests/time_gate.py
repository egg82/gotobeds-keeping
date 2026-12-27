"""Per-test time gate, a plugin tests/conftest.py registers: a test whose setup, call and teardown together take more than
the ceiling of wall clock fails, so a slow test fails CI the day it appears (docs/engineering/writing-code.md,
"Structural gates"). Wall clock, all three phases, because that is what a person waits on; a wait (a sleep, a timeout)
counts like work, so give the code an injected clock or a tiny timeout. pytest.ini's `timeout` stays above the ceiling
as the hang guard.

A passing test over the ceiling is run once more and fails only if it is over again: a shared runner's slow moment is not
a slow test, and one that is slow every time is. The second run counts, whichever way it falls, and has pytest-timeout's
hang guard to itself.

Every second run is logged as one `test.retimed` line (tools/retimes.py reads them): to the file RETIME_LOG names when it
is set, else to stderr. A test that keeps passing on its retime is creeping toward the ceiling, and the nightly reports
one retimed on three nights on its `nightly-red` issue, without failing the run.

The ceiling is 4 s (Ostmere's, measured there). TEST_CEILING_S overrides it only for a deliberately slow run or this
gate's own test; never raise it to let a test through. Ask first whether the test should exist, then make it faster;
splitting it passes the ceiling and costs the same."""
import logging
import os
import sys

import pytest
from _pytest.runner import runtestprotocol

from gotobeds_app import logs

LOG = logging.getLogger("gotobeds.tests")
OUTER = pytest.StashKey[list[logging.Handler]]()
GUARD = pytest.StashKey[object]()


def ceiling() -> float:
    return float(os.environ.get("TEST_CEILING_S", "4.0"))


def spent(reports: list[pytest.TestReport]) -> float:
    return sum(r.duration for r in reports)


def over(reports: list[pytest.TestReport]) -> bool:
    return all(r.passed for r in reports) and spent(reports) > ceiling()


def pytest_configure(config: pytest.Config) -> None:
    """A nested pytest (this gate's own test) swaps the handler in and puts the outer one back on unconfigure."""
    path = os.environ.get("RETIME_LOG")
    handler: logging.Handler = logging.FileHandler(path) if path else logging.StreamHandler(sys.__stderr__)
    handler.setFormatter(logs.Logfmt())
    config.stash[OUTER] = LOG.handlers[:]
    LOG.handlers[:] = [handler]
    LOG.setLevel(logging.INFO)
    LOG.propagate = False


def pytest_unconfigure(config: pytest.Config) -> None:
    for handler in LOG.handlers:
        handler.close()
    LOG.handlers[:] = config.stash[OUTER]


@pytest.hookimpl(optionalhook=True)
def pytest_timeout_set_timer(item: pytest.Item, settings: object) -> None:
    """Keeps what pytest-timeout arms its hang guard with; returning nothing leaves it to start the timer."""
    item.stash[GUARD] = settings


def rearm(item: pytest.Item) -> None:
    """pytest-timeout arms one hang guard around this whole hook; start it again, so the second run is not left what the
    first did not spend."""
    if GUARD in item.stash:
        item.ihook.pytest_timeout_cancel_timer(item=item)
        item.ihook.pytest_timeout_set_timer(item=item, settings=item.stash[GUARD])


def pytest_runtest_protocol(item: pytest.Item, nextitem: pytest.Item | None) -> bool:
    item.ihook.pytest_runtest_logstart(nodeid=item.nodeid, location=item.location)
    reports = runtestprotocol(item, nextitem=nextitem, log=False)
    if over(reports):
        first = spent(reports)
        rearm(item)
        reports = runtestprotocol(item, nextitem=nextitem, log=False)
        logs.info(LOG, "test.retimed", test=item.nodeid, first_s=first, second_s=spent(reports), ceiling_s=ceiling(),
                  passed=all(r.passed for r in reports) and not over(reports))
    if over(reports):
        teardown = reports[-1]
        teardown.outcome = "failed"
        teardown.longrepr = (f"{item.nodeid} took {spent(reports):.2f}s of wall clock with its setup and teardown, on "
                             f"two runs, over the {ceiling()}s per-test ceiling (tests/time_gate.py): delete it if nothing "
                             f"would break unnoticed without it, else make it faster; splitting it saves nothing")
    for report in reports:
        item.ihook.pytest_runtest_logreport(report=report)
    item.ihook.pytest_runtest_logfinish(nodeid=item.nodeid, location=item.location)
    return True
