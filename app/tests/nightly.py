"""Tests that play a whole game per case of one class run per pull request for one case of each class, and the rest nightly
(docs/engineering/writing-code.md, "Scope and test budget"). A plugin tests/conftest.py registers. A test or a parameter
marked `nightly` is deselected unless GOTOBEDS_NIGHTLY is set, as the nightly's `tests` job sets it, so a deselected case
is still collected and run there."""
import os
from collections.abc import Callable, Hashable, Iterable

import pytest

ENV = "GOTOBEDS_NIGHTLY"


def per_class[T](cases: Iterable[T], kind: Callable[[T], Hashable]) -> list[T | pytest.ParameterSet]:
    """`cases`, with the first of each class as it is and every later one marked `nightly`."""
    seen: set[Hashable] = set()
    marked: list[T | pytest.ParameterSet] = []
    for case in cases:
        first = kind(case) not in seen
        seen.add(kind(case))
        marked.append(case if first else pytest.param(case, marks=pytest.mark.nightly))
    return marked


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line("markers", "nightly: played whole per case; deselected unless GOTOBEDS_NIGHTLY is set")


def pytest_collection_modifyitems(config: pytest.Config, items: list[pytest.Item]) -> None:
    if os.environ.get(ENV):
        return
    later = [i for i in items if i.get_closest_marker("nightly")]
    if later:
        config.hook.pytest_deselected(items=later)
        items[:] = [i for i in items if i not in later]
