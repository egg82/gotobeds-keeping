"""The cart's lots as the page is told them (`api/views/sourcing.py`, `api/views/lots/cart.py`): a lot carries its payment choices
with the shop's holdings, buying one says the bought line with what was paid and what came, and the End sheet says the
cart goes on only on a cart afternoon with a lot left unbought."""
from dataclasses import replace

from gotobeds_app.api.line_views import LineView
from gotobeds_app.api.views.lots.cart import bought_line, cart_open
from gotobeds_app.api.views.end_slot import end_slot_view
from gotobeds_app.api.views.days.week import week_view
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
    assert views == {"herb_bed": False, "carter_order": False, "cart_spirits": True}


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
    assert _text(end_slot_view(one, WORLD).cart) == "Josiah's cart goes on to Coldhythe without your order."
    assert end_slot_view(replace(state, bought=(("carter_order", 2), ("cart_spirits", 2))), WORLD).cart is None
    assert end_slot_view(_afternoon(3), WORLD).cart is None


def test_the_strip_names_the_lots_goods_on_the_certain_days_only() -> None:
    def lots(today: int) -> dict[int, list[str]]:
        return {w.day.day: w.lots for w in week_view(replace(_afternoon(today), day=today), WORLD)}

    assert lots(2) == {2: ["Salt", "Spirits"], 3: [], 4: [], 5: [], 6: [], 7: [], 8: []}, "Friday (day 5) is past Tuesday's certain days"
    assert lots(3)[5] == ["Salt", "Spirits"]
