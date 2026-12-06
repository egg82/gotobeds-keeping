"""Bryony's sundew ask is reached on purpose, on the two mornings it comes unguided, and the test says so: a calendar
that no longer brings her fails it."""

import pytest

from gotobeds_app.engine import Source, apply, offers, schedule
from gotobeds_app.sim.supply import check_supply
from tests.sim_contract.lib import bryony_at_the_counter

ASK = "bryony_sundew"


@pytest.mark.parametrize("day", [4, 71])
def test_asking_bryony_for_sundew_puts_her_basket_on_a_day_the_calendar_showed_certain(day: int):
    """Regression: a sundew asked for on day 4 or 71 comes two days later, and her basket's day was once already shown
    certain, which the supply check read as what was shown not coming."""
    state, world = bryony_at_the_counter(day)
    offer = next((o for o in offers(state, world) if o.sourcing.id == ASK), None)
    assert offer is not None and offer.refused is None, "she is not at the counter with an ask that can be made"
    arrives = day + offer.sourcing.arrives_in_days
    assert arrives in {d.day for d in schedule(state, world).certain}, "the basket's day is not one the calendar showed"
    after = apply(state, Source(ASK), world)
    assert [(c.day, c.sourcing) for c in after.coming] == [(arrives, ASK)]
    assert check_supply(state, after, Source(ASK), world) == []
