"""The calendar names a visit still to come later in this slot only when it comes, reading the state the rest of the
slot leaves as it goes (`engine/standing/ways.py`, `on_calendar`), not an upper bound on what could ever hold."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, Slot, State, counter, on_calendar
from gotobeds_app.services import shipped
from tests.content.customers.story_world import story_world

WORLD = story_world(shipped())
SEVENTEEN = "bryony_asks_seventeen"


def fair_morning() -> State:
    """Bryony close, on the fair morning of day 89: her offer is at the counter, and her asking about seventeen waits on
    her having asked for a keeping, which nothing the rest of the slot leaves brings."""
    state = State(seed=1, day=89, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0)
    return replace(state, trust=(("bryony", 3),))


@pytest.mark.xfail(strict=True, reason="the loose bound names a visit that never comes (#468)")
def test_a_visit_waiting_on_what_the_slot_never_brings_is_not_on_the_calendar() -> None:
    state = fair_morning()
    assert counter(state, WORLD) == "bryony_offers_sundew"
    assert not on_calendar(state, WORLD, SEVENTEEN)
