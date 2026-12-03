"""The per-test time gate (tests/time_gate.py) fails a test that is over the ceiling on both of its runs, counting setup
and teardown, and passes one that is under it or over it only once. Run in a nested pytest with a tiny ceiling so the
proof costs a fraction of a second."""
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
        pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TEST_CEILING_S", "0.08")
    pytester.makepyfile(test_inner=INNER)
    result = pytester.runpytest("-p", "tests.time_gate", "-p", "no:cacheprovider")
    result.assert_outcomes(passed=5, errors=2)  # a teardown failure reports beside the passed call
    result.stdout.fnmatch_lines(["*test_slow_call took * on two runs, over the 0.08s per-test ceiling*"])
    result.stdout.fnmatch_lines(["*test_slow_in_teardown took * on two runs, over the 0.08s per-test ceiling*"])
    result.stdout.no_fnmatch_line("*test_fast took*")
    result.stdout.no_fnmatch_line("*test_slow_once took*")
