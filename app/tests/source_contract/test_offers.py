"""offers: each sourcing with what it would take and the refusal `Source` would give,
and the wire form of the command."""
import pytest

from gotobeds_app.engine import Refused, Source, World, apply, from_wire, offers, to_wire

from tests.source_contract import build as sb
from tests.visits_contract import build as vb

W = sb.world()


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


def test_an_offer_names_the_remedy_it_would_take() -> None:
    def takes(w: World) -> str | None:
        return next(o.takes for o in offers(vb.place(w, 2, "afternoon"), w) if o.sourcing.id == "cart")
    assert takes(W) == "bottle"
    assert takes(sb.world({"bottle": 0, "tea": 1})) == "tea"
    assert takes(sb.world({"bottle": 0, "tea": 0})) is None
    assert next(o.takes for o in offers(vb.place(W, 2, "afternoon"), W) if o.sourcing.id == "bed") is None


def test_the_wire_form() -> None:
    assert to_wire(Source("cart")) == ("source", {"sourcing": "cart"})
    assert from_wire("source", {"sourcing": "cart"}) == Source("cart")


@pytest.mark.parametrize("payload", [{}, {"sourcing": 3}, {"sourcing": "cart", "extra": 1}, {"recipe": "cart"}])
def test_a_bad_payload_is_refused(payload: dict[str, object]) -> None:
    with pytest.raises(Refused) as caught:
        from_wire("source", payload)
    assert caught.value.reason == "bad_payload"
