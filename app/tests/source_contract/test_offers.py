"""offers and sourceable: what the afternoon lists, each with what it would take and the refusal `Source` would give,
and the wire form of the command."""
import pytest

from gotobeds_app.engine import Offer, Refused, Source, World, apply, from_wire, offers, sourceable, to_wire

from tests.source_contract import build as sb
from tests.visits_contract import build as vb

W = sb.world()


def _ids(listed: tuple[Offer, ...]) -> list[str]:
    return [o.sourcing.id for o in listed]


def test_nothing_is_offered_outside_the_afternoon() -> None:
    for slot in ("morning", "night"):
        assert offers(vb.place(W, 2, slot), W) == ()
        assert sourceable(vb.place(W, 2, slot), W) == ()


def test_the_afternoon_lists_what_comes_today_in_content_order() -> None:
    assert _ids(offers(vb.place(W, 1, "afternoon"), W)) == ["bed", "big"]
    assert _ids(offers(vb.place(W, 2, "afternoon"), W)) == ["bed", "cart", "big"]


def test_each_offer_carries_the_refusal_source_gives() -> None:
    for w, day in ((W, 2), (sb.world({"bottle": 0}), 2), (W, 4), (W, 1)):
        state = vb.place(w, day, "afternoon")
        for offer in offers(state, w):
            try:
                apply(state, Source(offer.sourcing.id), w)
                got = None
            except Refused as refused:
                got = refused.reason
            assert offer.refused == got, (day, offer.sourcing.id)


def test_the_listed_refusals() -> None:
    by_id = {o.sourcing.id: o for o in offers(vb.place(sb.world({"bottle": 0}), 2, "afternoon"), sb.world({"bottle": 0}))}
    assert (by_id["bed"].refused, by_id["cart"].refused, by_id["big"].refused) == (None, "not_in_stock", "not_enough_hours")


def test_an_offer_names_the_remedy_it_would_take() -> None:
    def takes(w: World) -> str | None:
        return next(o.takes for o in offers(vb.place(w, 2, "afternoon"), w) if o.sourcing.id == "cart")
    assert takes(W) == "bottle"
    assert takes(sb.world({"bottle": 0, "tea": 1})) == "tea"
    assert takes(sb.world({"bottle": 0, "tea": 0})) is None
    assert next(o.takes for o in offers(vb.place(W, 2, "afternoon"), W) if o.sourcing.id == "bed") is None


def test_sourceable_is_the_offers_with_no_refusal() -> None:
    state = vb.place(W, 2, "afternoon")
    assert [s.id for s in sourceable(state, W)] == ["bed", "cart"]
    assert [s.id for s in sourceable(vb.place(W, 4, "afternoon"), W)] == []


def test_offers_change_nothing() -> None:
    state = vb.place(W, 2, "afternoon")
    offers(state, W)
    sourceable(state, W)
    assert state == vb.place(W, 2, "afternoon")


def test_the_wire_form() -> None:
    assert to_wire(Source("cart")) == ("source", {"sourcing": "cart"})
    assert from_wire("source", {"sourcing": "cart"}) == Source("cart")


@pytest.mark.parametrize("payload", [{}, {"sourcing": 3}, {"sourcing": "cart", "extra": 1}, {"recipe": "cart"}])
def test_a_bad_payload_is_refused(payload: dict[str, object]) -> None:
    with pytest.raises(Refused) as caught:
        from_wire("source", payload)
    assert caught.value.reason == "bad_payload"
