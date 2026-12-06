"""A day the Assessor's visit reaches a stage on is played, never folded into a run of passed days (#715,
docs/decisions/marsh.md, "A stage's day is played"). The calendar and ladder are test_assessor.py's: Cobb on Thursdays, a
keeping in each of the first three weeks, so his visit on day 18 weighs and the one on day 25 serves a notice."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Slot, State, preview_end_slot, preview_wait
from tests.marsh_contract.build import on
from tests.marsh_contract.test_assessor import SCENES, STUCK_FOUR, _played, world


def _eve() -> State:
    """The night of day 17, the ledger empty, the next played day 26."""
    return replace(on(17, STUCK_FOUR[:3]), slot=Slot.NIGHT)


@pytest.mark.xfail(strict=True, reason="#715: the weighing on day 18 is folded into the days a skip passes")
def test_a_skip_stops_on_the_day_a_stage_lands() -> None:
    w = world(scenes=SCENES, days=_played(17, 26))
    preview = preview_end_slot(_eve(), w)
    assert [d.day for d in preview.skipped] == []
    assert preview.arrives.day == 18


@pytest.mark.xfail(strict=True, reason="#715: a wait runs over the Thursday a stage lands on")
def test_a_wait_does_not_run_over_the_day_a_stage_lands() -> None:
    w = world(scenes=SCENES, days=_played(17, 20, 40))
    with pytest.raises(Exception) as raised:
        preview_wait(replace(_eve(), slot=Slot.MORNING), w, "chalk")
    assert getattr(raised.value, "reason", None) == "played_day_between"
