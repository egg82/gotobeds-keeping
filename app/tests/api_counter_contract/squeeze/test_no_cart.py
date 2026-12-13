"""Once no cart is left in a promise's window, its note says so in place of the cart's days (`LedgerView.no_cart`; #965):
playtest 6's days 36-38, the cart's one camphor lump on day 37 bought and made for Wilf, and Ivy's camphor ointment due
day 44 with no cart bringing camphor after it."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.ledger import LedgerView, ledger_entry
from gotobeds_app.services import shipped

WORLD = shipped().world()
IVY, WILF = "ivy_hands_chilblains", "wilf_hands_chilblains"


def ivy(day: int, slot: engine.Slot = engine.Slot.MORNING, **fields: object) -> LedgerView:
    ledger = (engine.Open(WILF, 38, "camphor_ointment", "gave_comfrey", set_aside=day > 37 or slot is not engine.Slot.MORNING),
              engine.Open(IVY, 44, "camphor_ointment", "gave_comfrey"))
    state = replace(replace(engine.new_game(1, WORLD), day=day, slot=slot, stock=(), ledger=ledger), **fields)
    return ledger_entry(state, WORLD, IVY, 44)


def said(entry: LedgerView) -> list[tuple[str, str]]:
    return [(n.ingredient.id, "".join(s.text for s in n.line.spans)) for n in entry.no_cart]


def test_the_cart_rotation_brings_no_camphor_after_day_37_in_her_window() -> None:
    assert engine.cart_days(WORLD, "camphor", 36, 44) == (37,)


def test_after_the_lump_went_to_wilf_her_note_says_no_cart_brings_it() -> None:
    entry = ivy(38)
    assert said(entry) == [("camphor", "No cart brings camphor before this falls due.")]
    assert entry.cart_next is None


def test_the_lump_bought_today_is_no_longer_on_the_cart() -> None:
    entry = ivy(37, engine.Slot.AFTERNOON, bought=(("cart_camphor", 37),))
    assert said(entry) == [("camphor", "No cart brings camphor before this falls due.")]
    assert entry.cart_next is None, "the dated cart line no longer names today's cart"


def test_while_a_cart_is_left_the_cart_line_stands() -> None:
    before = ivy(36)
    assert said(before) == [] and before.cart_next is not None and before.cart_next.day.day == 37
    unbought = ivy(37, engine.Slot.AFTERNOON)
    assert said(unbought) == [] and unbought.cart_next is not None, "today's lot is still on the cart until bought"
