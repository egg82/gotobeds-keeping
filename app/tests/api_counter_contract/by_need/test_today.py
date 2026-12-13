"""Today's cart is named for now, and says when it is the only one left in the window (`CartDayView.line`, `.last`; #965):
playtest 6's Wilf, whose only cart in the window came on the afternoon he was promised, and nothing said so."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.ledger import ledger_entry

from .lib import IVY, WORLD, ivy, said


def cart(state: engine.State):
    found = ledger_entry(state, WORLD, IVY, 44).cart_next
    assert found is not None
    return found


def test_a_cart_on_a_later_day_is_named_by_its_day_and_the_last_one_says_so() -> None:
    assert said(cart(ivy(36)).line) == "Needs camphor · Josiah's cart, Tuesday 10 March"
    assert said(cart(ivy(36)).last) == "No other cart brings it before this falls due.", "the only cart left in the window, though not today's"


def test_the_cart_today_is_this_afternoon_and_the_last_one_says_so() -> None:
    assert said(cart(ivy(37)).line) == "Needs camphor · Josiah's cart, this afternoon"
    assert said(cart(ivy(37)).last) == "No other cart brings it before this falls due."
    assert said(cart(ivy(37, engine.Slot.AFTERNOON)).line) == "Needs camphor · Josiah's cart, this afternoon"


def test_today_with_another_cart_left_has_no_second_clause() -> None:
    assert engine.cart_days(WORLD, "ginger", 23, 26) == (23, 26)
    state = ivy(23)
    state = replace(state, ledger=(engine.Open("ivy_stomach_chill", 26, "warm_ginger", "gave_ginger"),))
    found = ledger_entry(state, WORLD, "ivy_stomach_chill", 26).cart_next
    assert found is not None and said(found.line) == "Needs ginger · Josiah's cart, this afternoon" and found.last is None
