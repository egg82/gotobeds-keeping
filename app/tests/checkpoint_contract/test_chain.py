"""The upgrade chain has a step from every readable format below FORMAT, and `upgrade` runs them in order and refuses
what it cannot carry (`engine/stored/upgrades.py`)."""
from typing import Any

import pytest

from gotobeds_app import engine
from gotobeds_app.engine.state import Wire
from gotobeds_app.engine.stored import upgrades
from gotobeds_app.engine.stored.upgrades import Step


def test_the_chain_has_no_gap():
    assert upgrades.missing_upgrades() == []


def test_a_checkpoint_at_this_builds_format_is_read_as_stored():
    data: Wire = {"any": "thing"}
    assert upgrades.upgrade(engine.FORMAT, data) is data


def _planted(monkeypatch: pytest.MonkeyPatch, steps: dict[int, Step], fmt: int = 3) -> None:
    monkeypatch.setattr(upgrades, "FORMAT", fmt)
    monkeypatch.setattr(upgrades, "OLDEST_FORMAT", 1)
    monkeypatch.setattr(upgrades, "UPGRADES", steps)


def test_a_planted_gap_is_found_and_strands_the_formats_below_it(monkeypatch: pytest.MonkeyPatch):
    _planted(monkeypatch, {1: Step(lambda d: {**d, "one": True})})
    assert upgrades.missing_upgrades() == [2]
    with pytest.raises(ValueError, match="no step for FORMAT 2->3"):
        upgrades.upgrade(1, {})
    assert upgrades.upgrade(3, {"at": 3}) == {"at": 3}


def _seen(data: Any, step: int) -> Any:
    return {**data, "seen": [*data["seen"], step]}


def test_a_full_planted_chain_runs_each_step_once_in_order(monkeypatch: pytest.MonkeyPatch):
    _planted(monkeypatch, {1: Step(lambda d: _seen(d, 1)), 2: Step(lambda d: _seen(d, 2))})
    assert upgrades.missing_upgrades() == []
    assert upgrades.upgrade(1, {"seen": []}) == {"seen": [1, 2]}
    assert upgrades.upgrade(2, {"seen": []}) == {"seen": [2]}


@pytest.mark.parametrize("fmt", [0, 4])
def test_a_format_outside_the_readable_range_is_refused(monkeypatch: pytest.MonkeyPatch, fmt: int):
    _planted(monkeypatch, {1: Step(dict), 2: Step(dict)})
    with pytest.raises(ValueError, match="is outside 1..3"):
        upgrades.upgrade(fmt, {})


def test_retired_ids_are_every_steps_by_kind(monkeypatch: pytest.MonkeyPatch):
    _planted(monkeypatch, {1: Step(dict, {"beat": frozenset({"a"})}), 2: Step(dict, {"beat": frozenset({"b"}), "ring": frozenset({"r"})})})
    assert upgrades.retired() == {"beat": {"a", "b"}, "ring": {"r"}}


def _raises(data: Any) -> Any:
    return data["missing"]


def test_a_step_that_raises_is_named_by_its_format_and_the_error_class(monkeypatch: pytest.MonkeyPatch):
    _planted(monkeypatch, {1: Step(dict), 2: Step(_raises)})
    with pytest.raises(upgrades.Unreadable) as unread:
        upgrades.upgrade(1, {"held": "a payload"})
    assert unread.value.cause == "UPGRADES[2] failed: KeyError"
    assert upgrades.upgrade(3, {}) == {}
