"""Source: what refuses it, and what an accepted one spends, takes and brings."""
from gotobeds_app.engine import Source, Wait, apply

from tests.source_contract import build as sb
from tests.visits_contract import build as vb

W = sb.world()


def test_the_herb_bed_spends_its_hours_and_brings_its_plants_for_nothing() -> None:
    before = vb.place(W, 1, "afternoon")
    after = apply(before, Source("bed"), W)
    assert after.hours_left == before.hours_left - 2
    assert after.held("root") == before.held("root") + 1 and after.held("fern") == before.held("fern") + 2
    assert after.held("bottle") == before.held("bottle") and after.held("tea") == before.held("tea")
    assert (after.day, after.slot, after.turn) == (before.day, before.slot, before.turn + 1)
    assert after.ledger == before.ledger and after.results == before.results


def test_the_cart_takes_a_later_wanted_remedy_when_the_first_is_not_held() -> None:
    w = sb.world({"bottle": 0, "tea": 2})
    after = apply(vb.place(w, 2, "afternoon"), Source("cart"), w)
    assert after.held("tea") == 1 and after.held("salt") == 2


def test_only_one_remedy_is_taken_when_both_are_held() -> None:
    w = sb.world({"bottle": 1, "tea": 1})
    after = apply(vb.place(w, 2, "afternoon"), Source("cart"), w)
    assert (after.held("bottle"), after.held("tea")) == (0, 1)


def test_only_the_afternoon_sources() -> None:
    sb.refuses(vb.place(W, 1, "morning"), Source("bed"), W, "wrong_slot")
    sb.refuses(vb.place(W, 2, "night"), Source("cart"), W, "wrong_slot")


def test_an_event_sourcing_comes_only_on_its_days() -> None:
    for day in (1, 3, 4, 5, 8):
        sb.refuses(vb.place(W, day, "afternoon"), Source("cart"), W, "not_today")
    assert apply(vb.place(W, 9, "afternoon"), Source("cart"), W).held("salt") == 2


def test_a_closed_slot_refuses_it() -> None:
    sb.refuses(vb.place(W, 4, "afternoon"), Source("bed"), W, "slot_closed")


def test_more_hours_than_are_left_refuses_it() -> None:
    sb.refuses(vb.place(W, 1, "afternoon"), Source("big"), W, "not_enough_hours")
    state = apply(vb.place(W, 1, "afternoon"), Wait(3), W)
    sb.refuses(state, Source("bed"), W, "not_enough_hours")


def test_hours_exactly_left_are_enough() -> None:
    state = apply(vb.place(W, 1, "afternoon"), Wait(2), W)
    assert apply(state, Source("bed"), W).hours_left == 0


def test_nothing_wanted_held_refuses_it() -> None:
    w = sb.world({"bottle": 0, "tea": 0})
    sb.refuses(vb.place(w, 2, "afternoon"), Source("cart"), w, "not_in_stock")
