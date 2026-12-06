"""A day the Assessor's visit reaches a stage on is played, never folded into a run of passed days (#715,
docs/decisions/marsh.md, "A stage's day is played"). The calendar and ladder are test_assessor.py's: Cobb on Thursdays, a
keeping in each of the first three weeks, so his visit on day 18 weighs and the one on day 25 serves a notice."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, Refused, Slot, State, apply, counter, preview_end_slot, preview_wait
from tests.marsh_contract.build import on
from tests.marsh_contract.test_assessor import SCENES, STUCK_FOUR, _played, world


def _eve() -> State:
    """The night of day 17, the ledger empty, the next played day 26."""
    return replace(on(17, STUCK_FOUR[:3]), slot=Slot.NIGHT)


def test_a_skip_stops_on_the_day_a_stage_lands_and_plays_its_scene_that_afternoon() -> None:
    w = world(scenes=SCENES, days=_played(17, 26))
    preview = preview_end_slot(_eve(), w)
    assert [d.day for d in preview.skipped] == [] and preview.arrives.day == 18
    landed = apply(_eve(), EndSlot(), w)
    assert (landed.day, landed.slot, counter(landed, w)) == (18, Slot.AFTERNOON, "weighs")


def test_a_skip_from_the_next_morning_stops_on_the_next_stage_too() -> None:
    w = world(scenes=SCENES, days=_played(17, 40))
    week_on = replace(on(18, STUCK_FOUR[:3]), slot=Slot.NIGHT)
    assert preview_end_slot(week_on, w).arrives.day == 25


def test_a_wait_does_not_run_over_the_day_a_stage_lands() -> None:
    w = world(scenes=SCENES, days=_played(17, 20, 40))
    with pytest.raises(Refused) as raised:
        preview_wait(replace(_eve(), slot=Slot.MORNING), w, "chalk")
    assert raised.value.reason == "played_day_between"


def test_a_visit_that_reaches_no_stage_stops_nothing() -> None:
    w = world(scenes=SCENES, days=_played(17, 26))
    still = replace(on(17, STUCK_FOUR[:1]), slot=Slot.NIGHT)
    assert preview_end_slot(still, w).arrives.day == 26
