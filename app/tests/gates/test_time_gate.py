"""The per-test time gate (tests/time_gate.py) fails a test that is over the ceiling on both of its runs, counting setup
and teardown, and passes one that is under it or over it only once. Run in a nested pytest with a tiny ceiling so the
proof costs a fraction of a second."""
import re
from pathlib import Path

import pytest

INNER = """
import time
import pytest

RUNS = []

def slow_the_first_time(name):
    RUNS.append(name)
    if RUNS.count(name) == 1:
        time.sleep(0.1)

@pytest.fixture
def slow_teardown():
    yield
    time.sleep(0.1)

def test_fast():
    RUNS.append("fast")

def test_slow_once():
    slow_the_first_time("once")

def test_slow_call():
    RUNS.append("call")
    time.sleep(0.1)

def test_slow_in_teardown(slow_teardown):
    RUNS.append("teardown")

def test_zz_each_slow_one_ran_twice_and_the_fast_one_once():
    assert [RUNS.count(n) for n in ("fast", "once", "call", "teardown")] == [1, 2, 2, 2]
"""


def test_a_test_over_the_ceiling_twice_fails_and_one_over_it_once_passes(
        pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    monkeypatch.setenv("TEST_CEILING_S", "0.08")
    monkeypatch.setenv("RETIME_LOG", str(tmp_path / "retimes.log"))  # never the outer run's file: the nightly counts that
    pytester.makepyfile(test_inner=INNER)
    result = pytester.runpytest("-p", "tests.time_gate", "-p", "no:cacheprovider")
    result.assert_outcomes(passed=5, errors=2)  # a teardown failure reports beside the passed call
    result.stdout.fnmatch_lines(["*test_slow_call took * on two runs, over the 0.08s per-test ceiling*"])
    result.stdout.fnmatch_lines(["*test_slow_in_teardown took * on two runs, over the 0.08s per-test ceiling*"])
    result.stdout.no_fnmatch_line("*test_fast took*")
    result.stdout.no_fnmatch_line("*test_slow_once took*")


def test_a_retime_is_logged_once_with_both_timings_and_a_fast_test_logs_nothing(
        pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    log = tmp_path / "retimes.log"
    monkeypatch.setenv("TEST_CEILING_S", "0.08")
    monkeypatch.setenv("RETIME_LOG", str(log))
    pytester.makepyfile(test_inner=INNER)
    pytester.runpytest("-p", "tests.time_gate", "-p", "no:cacheprovider")
    lines = log.read_text().splitlines()
    once = [line for line in lines if "test_slow_once" in line]
    assert len(once) == 1 and len(lines) == 3  # once, call and teardown; the fast test and the checker log none
    fields = dict(re.findall(r"(\w+)=(\S+)", once[0]))
    assert fields["event"] == "test.retimed" and fields["passed"] == "true" and fields["ceiling_s"] == "0.08"
    assert float(fields["first_s"]) > 0.08 and float(fields["second_s"]) < 0.08
    assert [dict(re.findall(r"(\w+)=(\S+)", line))["passed"] for line in lines if "test_slow_call" in line] == ["false"]


GUARDED = """
import time
import pytest

RUNS = []

@pytest.mark.timeout({guard}, method="signal")
def test_retimed():
    RUNS.append(1)
    time.sleep({first} if len(RUNS) == 1 else {second})
"""


def guarded(pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, ceiling: float, **times: float):
    """One test run over the ceiling and then retimed, under its own hang guard (a signal, so it fails and no more)."""
    monkeypatch.setenv("TEST_CEILING_S", str(ceiling))
    monkeypatch.setenv("RETIME_LOG", str(tmp_path / "retimes.log"))
    pytester.makepyfile(test_inner=GUARDED.format(**times))
    return pytester.runpytest("-p", "tests.time_gate", "-p", "no:cacheprovider")


def test_the_second_run_has_a_hang_guard_of_its_own(
        pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    result = guarded(pytester, monkeypatch, tmp_path, 0.15, guard=0.25, first=0.16, second=0.1)  # both: over the guard
    result.assert_outcomes(passed=1)


def test_a_hang_on_the_second_run_is_still_stopped(
        pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    result = guarded(pytester, monkeypatch, tmp_path, 0.1, guard=0.2, first=0.11, second=2)
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*Timeout*0.2s*"])
