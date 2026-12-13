"""Leaving the slot where the last in-window cart for an open need goes unbought (`EndSlotPreviewView.cart_last`; #965),
after the line saying the cart goes on."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.end_slot import end_slot_view

from .lib import WORLD, ivy, said


def lines(state: engine.State) -> list[str | None]:
    return [said(x) for x in end_slot_view(state, WORLD).cart_last]


def test_the_last_cart_unbought_names_the_promise_it_leaves_short() -> None:
    state = ivy(37, engine.Slot.AFTERNOON, wilf=True)
    assert lines(state) == ["No other cart brings camphor before Ivy's camphor ointment is due."]
    assert end_slot_view(state, WORLD).cart is not None


def test_nothing_when_another_cart_is_left_or_the_lot_was_bought_or_it_is_not_the_afternoon() -> None:
    assert lines(ivy(36, engine.Slot.AFTERNOON)) == [], "no cart today"
    assert lines(ivy(37, engine.Slot.MORNING, wilf=True)) == [], "the cart comes in the afternoon"
    assert lines(ivy(37, engine.Slot.AFTERNOON, wilf=True, bought=(("cart_camphor", 37),))) == [], "the lump is bought"
    held = ivy(37, engine.Slot.AFTERNOON, wilf=True, stock=(("camphor", 1),))
    assert lines(held) == [], "the shop holds it"


def test_a_promise_set_aside_needs_no_cart() -> None:
    state = ivy(37, engine.Slot.AFTERNOON, wilf=True)
    aside = replace(state, ledger=tuple(replace(o, set_aside=True) for o in state.ledger))
    assert lines(aside) == []
