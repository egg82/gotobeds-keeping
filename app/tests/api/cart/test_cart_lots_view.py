"""The cart's lots as the page is told them (`api/views/sourcing.py`, `api/views/lots/cart.py`): a lot carries its payment choices
with the shop's holdings, buying one says the bought line with what was paid and what came, and the End sheet says the
cart goes on only on a cart afternoon with a lot left unbought."""
from dataclasses import replace

from gotobeds_app.api.line_views import LineView
from gotobeds_app.api.views.lots.cart import bought_line, cart_open
from gotobeds_app.api.views.end_slot import end_slot_view
from gotobeds_app.api.views.days.week import cart_line
from gotobeds_app.api.views.sourcing import sourcing_view
from gotobeds_app.engine import Slot, Source, apply, new_game
from tests.sim_contract.lib import library

WORLD = library().world()


def _afternoon(day: int, **held: int):
    return replace(new_game(1, WORLD), day=day, slot=Slot.AFTERNOON, hours_left=4, stock=tuple(sorted(held.items())))


def _text(view: LineView | None) -> str:
    assert view is not None
    return "".join(s.text for s in view.spans)


def test_a_lot_lists_what_it_takes_with_the_words_and_what_the_shop_holds() -> None:
    views = {v.id: v for v in sourcing_view(_afternoon(2, sage=1), WORLD)}
    lot = views["carter_order"]
    assert lot.lot and lot.hours == 1 and lot.comes_with == "The carter"
    assert [(p.id, p.said, p.held) for p in lot.pays] == [
        ("bottled_stock", "bottle", 0), ("sleep_tea", "sleep tea", 0), ("salted_eel", "salted eel", 0), ("sage", "sage", 1),
        ("bog_myrtle", "bog myrtle", 0)]
    assert views["herb_bed"].lot is False and views["herb_bed"].pays == []


def test_a_lot_bought_today_is_marked_so_in_the_sourcing() -> None:
    state = replace(_afternoon(2, sage=1), bought=(("cart_spirits", 2), ("carter_order", 1)))
    views = {v.id: v.bought for v in sourcing_view(state, WORLD)}
    assert views == {"herb_bed": False, "carter_order": False, "cart_spirits": True, "cart_ginger": False}


def test_buying_a_lot_says_what_was_paid_and_what_came() -> None:
    before = _afternoon(2, sage=1)
    command = Source("carter_order", "sage")
    line = bought_line(before, apply(before, command, WORLD), command, WORLD)
    assert [_text(v) for v in line] == ["Josiah takes your sage and hands down the salt."]
    other = Source("herb_bed")
    assert bought_line(before, apply(before, other, WORLD), other, WORLD) == []


def test_the_end_sheet_says_the_cart_goes_on_while_any_lot_is_unbought() -> None:
    state = _afternoon(2, sage=1)
    assert cart_open(state, WORLD)
    assert _text(end_slot_view(state, WORLD).cart) == "Josiah's cart goes on to Coldhythe without your order."
    assert end_slot_view(state, WORLD).lets_go
    one = replace(state, bought=(("carter_order", 2),))
    assert _text(end_slot_view(one, WORLD).cart) == "Josiah's cart goes on to Coldhythe with the ginger and spirits."
    other = replace(state, bought=(("cart_spirits", 2), ("cart_ginger", 2)))
    assert _text(end_slot_view(other, WORLD).cart) == "Josiah's cart goes on to Coldhythe with the salt."
    assert end_slot_view(replace(state, bought=(("carter_order", 2), ("cart_spirits", 2), ("cart_ginger", 2))), WORLD).cart is None
    assert end_slot_view(_afternoon(3), WORLD).cart is None


def test_the_line_under_the_strip_names_the_next_cart_and_its_goods() -> None:
    assert cart_line(_afternoon(2), WORLD) == "Josiah's cart today: salt, spirits, ginger."
    assert cart_line(_afternoon(3), WORLD) == "Next cart, Friday: mustard seed, camphor, goose fat."
    assert cart_line(_afternoon(6), WORLD) is None, "Tuesday (day 9) is past the days the calendar shows"
    assert cart_line(_afternoon(7), WORLD) == "Next cart, Tuesday: salt, cloves, pearl barley."
