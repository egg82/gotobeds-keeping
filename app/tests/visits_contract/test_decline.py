"""Decline: an offer turned down at the counter or from the ledger records `"declined"`, leaves the ledger, costs no
hours and moves no trust; promised work and beats that are not offers are refused."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Decline, Next, Open, Refused, apply, counter, from_wire, is_offer, to_wire

from tests.visits_contract import build as b


def test_declining_the_offer_at_the_counter_records_declined_and_opens_nothing() -> None:
    w = b.world([(1, b.day_of(["d_three", "s_one"]))])
    before = b.start(w)
    after = apply(before, Decline("d_three"), w)
    assert after.results == (("d_three", "declined"),)
    assert after.ledger == ()
    assert counter(after, w) == "s_one"
    assert after.hours_left == before.hours_left
    assert after.trust == before.trust


def test_declining_an_open_commission_takes_it_off_the_ledger() -> None:
    w = b.world([(1, b.day_of(["d_three", "s_one"]))])
    let_go = apply(b.start(w), Next(), w)
    assert let_go.ledger == (Open("d_three", 4),)
    after = apply(let_go, Decline("d_three"), w)
    assert after.ledger == ()
    assert after.results == (("d_three", "declined"),)
    assert counter(after, w) == "s_one"


def test_promised_work_is_not_declined() -> None:
    w = b.world([(1, b.day_of(["d_three"]))])
    owed = replace(apply(b.start(w), Next(), w), ledger=(Open("d_three", 4, owes="tea", outcome="cured"),))
    with pytest.raises(Refused) as refused:
        apply(owed, Decline("d_three"), w)
    assert refused.value.reason == "already_owed"


@pytest.mark.parametrize("beat", ["t_one", "s_one", "d_free"])
def test_a_beat_that_offers_no_work_is_not_declined(beat: str) -> None:
    w = b.world([(1, b.day_of([beat]))])
    assert not is_offer(w, beat)
    with pytest.raises(Refused) as refused:
        apply(b.start(w), Decline(beat), w)
    assert refused.value.reason == "not_here"


def test_an_offer_neither_at_the_counter_nor_open_is_not_declined() -> None:
    w = b.world([(1, b.day_of(["s_one", "d_three"]))])
    with pytest.raises(Refused) as refused:
        apply(b.start(w), Decline("d_three"), w)
    assert refused.value.reason == "not_here"


def test_decline_round_trips_through_its_wire_form() -> None:
    assert to_wire(Decline("d_three")) == ("decline", {"visit": "d_three"})
    assert from_wire(*to_wire(Decline("d_three"))) == Decline("d_three")
