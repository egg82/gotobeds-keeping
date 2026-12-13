"""The rings the night's work lists (`back_room/renewal.py`, `night_renewals`): a slack ring that can be tied again tonight
and whose last renewable night falls in the week strip's week, by day as at night. The back room's "work waiting" step
counts that same set (`back_room/doable.py`), so a slack ring whose last night is past the week does not fire it."""
from dataclasses import replace

from gotobeds_app.engine import Slot, World, content_from_data, night_renewals, renewals
from gotobeds_app.engine.back_room.doable import doable_tonight, refusals
from tests.back_room_contract import build as back_room
from tests.back_room_contract.build import RING_DUE_DAY
from tests.rings_contract.build import Case, content_data, hung_and_clear, night_of
from tests.visits_contract.build import calendar


def world(slack: int | None = None) -> World:
    data = content_data()
    if slack is not None:
        data["rings"][0] |= {"slack": slack}
    return World(calendar(), content_from_data(data), {"case": Case()}, {"k": back_room.Keeping()})


def test_a_slack_ring_whose_last_night_is_in_the_week_is_night_work_by_day_and_at_night() -> None:
    w = world()
    night = night_of(hung_and_clear(w), RING_DUE_DAY)
    assert [r.ring for r in night_renewals(night, w)] == ["r"]
    assert [r.ring for r in night_renewals(replace(night, slot=Slot.MORNING), w)] == ["r"]
    assert night_renewals(night_of(hung_and_clear(w), RING_DUE_DAY - 1), w) == ()


def test_a_ring_slack_past_the_week_stays_on_the_wall_alone_until_its_last_night_comes_into_it() -> None:
    w = world(slack=10)
    s = hung_and_clear(w)
    early, late = night_of(s, RING_DUE_DAY), night_of(s, RING_DUE_DAY + 3)
    assert [r.ring for r in renewals(early, w)] == ["r"] and night_renewals(early, w) == ()
    assert [r.ring for r in night_renewals(late, w)] == ["r"]


def test_the_work_waiting_step_counts_the_night_works_rings_and_no_other() -> None:
    w = world(slack=10)
    s = hung_and_clear(w)
    assert refusals(night_of(s, RING_DUE_DAY), w) == []
    assert refusals(night_of(s, RING_DUE_DAY + 3), w) == [None]
    assert not doable_tonight(night_of(s, RING_DUE_DAY), w)
