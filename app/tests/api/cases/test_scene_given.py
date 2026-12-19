"""A scene line that names what was given says it (docs/decisions/counter.md, "The front room's ordinary customers"): Nan's
day-nine answer names the remedy given at her chesty cough, whether or not that was her first case of the season."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from tests.content.i6c.test_nan_lines import W, served as nan_served

SAID = {True: ("nan_first_case_right", 'That "Horehound syrup" shifted it.'),
        False: ("nan_first_case_wrong", 'That "Elderberry syrup" did nothing for me.')}


def line(state: engine.State, line_id: str) -> str:
    seen: dict[str, str] = {}
    for _ in range(40):
        view = counter_view(state, W)
        if view is None:
            break
        seen.update({x.id: "".join(s.text for s in x.spans) for x in view.lines})
        state = engine.apply(state, engine.Next(), W)
    return seen[line_id]


@pytest.mark.parametrize("right", [True, False])
@pytest.mark.parametrize("first_case", [True, False])
def test_the_scene_names_what_was_given_by_the_record_of_her_visit(right: bool, first_case: bool) -> None:
    served = nan_served(right)
    state = replace(served, day=9, slot=engine.Slot.AFTERNOON, hours_left=4, beat=0,
                    first_cases=served.first_cases if first_case else ())
    line_id, start = SAID[right]
    assert line(state, line_id).startswith(start)
