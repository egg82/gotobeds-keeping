"""The per-test time gate (tests/time_gate.py) fails a test over the ceiling, counting setup and teardown, and passes
one under it. Run in a nested pytest with a tiny ceiling so the proof costs a fraction of a second."""
import pytest

INNER = """
import time
import pytest

@pytest.fixture
def slow_teardown():
    yield
    time.sleep(0.15)

def test_fast():
    pass

def test_slow_call():
    time.sleep(0.15)

def test_slow_in_teardown(slow_teardown):
    pass
"""


def test_a_test_over_the_ceiling_fails(pytester: pytest.Pytester, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("TEST_CEILING_S", "0.1")
    pytester.makepyfile(test_inner=INNER)
    result = pytester.runpytest("-p", "tests.time_gate", "-p", "no:cacheprovider")
    result.assert_outcomes(passed=3, errors=2)  # a teardown failure reports beside the passed call
    result.stdout.fnmatch_lines(["*test_slow_call took * over the 0.1s per-test ceiling*"])
    result.stdout.fnmatch_lines(["*test_slow_in_teardown took * over the 0.1s per-test ceiling*"])
    result.stdout.no_fnmatch_line("*test_fast took*")
