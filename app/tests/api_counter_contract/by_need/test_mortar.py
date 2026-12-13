"""The Mortar card's needs line follows the selected recipient (`ForView.cart_next`, `.no_cart`; #965): the promise's own cart
line when it is owed to someone, the generic source (no date promised) for the shelf."""
from gotobeds_app import engine
from gotobeds_app.api.stock_views import RecipeView, recipes_view

from .lib import IVY, WORLD, ivy, said


def card(state: engine.State) -> RecipeView:
    return next(r for r in recipes_view(state, WORLD) if r.id == "camphor_ointment")


def test_owed_to_someone_the_card_carries_that_promises_cart_line() -> None:
    for_ivy = card(ivy(37)).owed_to[0]
    assert for_ivy.visit == IVY
    assert for_ivy.cart_next is not None and said(for_ivy.cart_next.line) == "Needs camphor · Josiah's cart, this afternoon"
    assert said(for_ivy.cart_next.last) == "No other cart brings it before this falls due."
    assert card(ivy(36)).owed_to[0].cart_next is not None


def test_with_no_cart_left_it_says_so() -> None:
    owed = card(ivy(38, wilf=True)).owed_to
    assert [said(n.line) for n in owed[0].no_cart] == ["No cart brings camphor before this falls due."]
    assert owed[0].cart_next is None
