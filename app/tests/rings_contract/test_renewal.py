"""Renewing from the wall (`back_room/renewal.py`): a slack ring is renewed at night in one tap, with no threading,
taking the night's hours and the next keeping's price, and is due a year on; a tight ring offers nothing; the listing the wall offers is what `Renew` does."""
from dataclasses import replace

from gotobeds_app.engine import (
    NIGHT_WORK_HOURS, SLACK_DAYS, Hung, Refused, Renew, Slot, apply, from_wire, keeping_price, renewals,
    to_wire, years_spent,
)
from gotobeds_app.engine.endings.fixed import fixed_everything
from tests.back_room_contract.build import RING_DUE_DAY
from tests.ending_contract.shipped_walk import fates_met, shipped_world
from tests.rings_contract.build import HOLDERS, hung_and_clear, night_of, world
from tests.visits_contract.build import refusal

NEXT_YEAR = RING_DUE_DAY + 365


def test_renewing_a_slack_ring_pays_a_keeping_spends_the_night_and_moves_it_a_year_on() -> None:
    w = world()
    for day in (RING_DUE_DAY, RING_DUE_DAY + SLACK_DAYS - 1):
        night = night_of(hung_and_clear(w), day)
        after = apply(night, Renew("r"), w)
        assert after.wall == (Hung("r", NEXT_YEAR, HOLDERS),) and after.workings == (*night.workings, (night.day, "keeping"))
        assert years_spent(after, w) - years_spent(night, w) == keeping_price(night)
        assert after.hours_left == night.hours_left - NIGHT_WORK_HOURS and after.ledger == night.ledger


def test_a_renewal_counts_as_a_keeping_and_rules_out_everyone_else_all_right() -> None:
    w = world()
    night = fates_met(night_of(hung_and_clear(w), RING_DUE_DAY))
    assert fixed_everything(night, shipped_world())
    assert not fixed_everything(apply(night, Renew("r"), w), shipped_world())


def test_a_tight_ring_is_not_renewed() -> None:
    w = world()
    assert refusal(night_of(hung_and_clear(w), RING_DUE_DAY - 1), Renew("r"), w) == "no_renewal"


def test_the_wall_lists_slack_rings_only_with_the_price_and_refusal_renew_gives() -> None:
    w = world()
    s = hung_and_clear(w)
    assert renewals(night_of(s, RING_DUE_DAY - 1), w) == ()
    night = night_of(s, RING_DUE_DAY)
    [listed] = renewals(night, w)
    assert (listed.ring, listed.hours, listed.years, listed.refused) == ("r", NIGHT_WORK_HOURS, keeping_price(night), None)
    [morning] = renewals(replace(night, slot=Slot.MORNING), w)
    assert morning.refused == "not_night"
    assert refusal(replace(night, slot=Slot.MORNING), Renew("r"), w) == morning.refused


def test_renew_round_trips_on_the_wire() -> None:
    command = Renew("r")
    assert to_wire(command) == ("renew", {"ring": "r"})
    assert from_wire(*to_wire(command)) == command
    payloads: list[dict[str, object]] = [{}, {"ring": 1}, {"ring": "r", "charms": ["a", "b", "c"]}, {"ring": "r", "x": 1}]
    for payload in payloads:
        try:
            from_wire("renew", payload)
        except Refused as refused:
            assert refused.reason == "bad_payload"
        else:
            raise AssertionError(payload)
