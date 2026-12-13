"""A ring on the week strip (`api/views/days/week.py`, #963): a ring shows its `strip` label on its last renewable day
(`holds_through`), as a commission shows on its due day; a ring chosen to give way shows on no day."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.days.week import week_view
from tests.content.test_wat_second_visit import WORLD
from tests.rings_contract.test_chosen_lapse import served_alms_lapse


def rings_by_day(state: engine.State) -> dict[int, list[str]]:
    return {d.day.day: d.rings for d in week_view(state, WORLD) if d.rings}


def test_wats_rings_show_on_their_last_renewable_days_and_the_one_let_go_on_none():
    assert rings_by_day(served_alms_lapse()) == {42: ["Ferry"], 46: ["Girl"]}


def test_every_ring_kept_shows_on_its_day_once_none_is_let_go():
    state = served_alms_lapse()
    kept = replace(state, wall=tuple(replace(h, let_lapse=False) for h in state.wall))
    assert rings_by_day(kept) == {42: ["Ferry"], 46: ["Alms", "Girl"]}


def test_a_ring_past_the_strips_week_shows_on_none_of_its_days():
    assert rings_by_day(replace(served_alms_lapse(), day=47)) == {}
