"""Every opener of the days-passed line is said on the recap and none is said without it (the End sheet's `skip_line`
shows the facts before the days pass, where they are a forecast, `docs/decisions/days.md`, "Every played day is worth
playing"). Keyed on the ids of the fragments said, never on their words."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.views.days import passed as view
from gotobeds_app.engine.content.kinds.days_passed import COUNT_CASES
from gotobeds_app.services import shipped

WORLD = shipped().world()
PASSED = WORLD.content.days_passed
assert PASSED is not None
START = engine.new_game(1, WORLD)

PASSES = {
    "day": (range(3, 4), 1), "day_quiet": (range(3, 4), 2), "days_quiet": (range(7, 9), 3), "days": (range(2, 4), 2),
    "month": (range(90, 121), 31), "month_over": (range(90, 132), 42), "months": (range(8, 69), 61),
    "months_over": (range(8, 76), 68), "nearly_months": (range(8, 68), 60),
}


def _ids_said(monkeypatch: pytest.MonkeyPatch, days: range, later: int, opener: bool) -> set[str]:
    ids: list[str] = []
    said = view._said

    def record(world: engine.World, state: engine.State, line: str, fills: dict[str, str]) -> str:
        ids.append(line)
        return said(world, state, line, fills)

    monkeypatch.setattr(view, "_said", record)
    after = replace(START, day=days.stop)
    view.days_passed_line(after, WORLD, [engine.day_facts(after, WORLD, d) for d in days], later, opener=opener)
    return set(ids)


def test_every_count_case_has_a_pass_that_says_it() -> None:
    assert set(PASSES) == set(COUNT_CASES)


@pytest.mark.parametrize("case", COUNT_CASES)
def test_the_recap_says_its_opener_and_the_end_sheet_none(monkeypatch: pytest.MonkeyPatch, case: str) -> None:
    days, later = PASSES[case]
    assert PASSED.counts[case] in _ids_said(monkeypatch, days, later, opener=True)
    assert not set(PASSED.counts.values()) & _ids_said(monkeypatch, days, later, opener=False)
