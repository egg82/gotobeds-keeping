"""The calendar's list of waits carries what its rows draw; the days a wait passes come from the preview of the one row
opened. After an ending where play continues, every feast and event is a long empty run of days."""
import dataclasses

import pytest

from gotobeds_app import engine
from gotobeds_app.api.time_views import waitables_view
from gotobeds_app.services import shipped

LIST_BYTES = 12_000


@pytest.mark.xfail(strict=True, reason="the list carries every day of every preview (~380 KB at day 430)")
def test_the_list_of_waits_after_a_long_run_is_a_few_kilobytes() -> None:
    world = shipped().world()
    state = dataclasses.replace(engine.new_game(3, world), day=430)
    view = waitables_view(state, world)
    assert any(w.refused is None for w in view.items), "control: the rows are there"
    assert len(view.model_dump_json()) < LIST_BYTES
