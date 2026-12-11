"""The cart's lots as the page is told them (`api/views/sourcing.py`, `api/views/cart.py`): a lot carries its payment choices
with the shop's holdings, buying one says the bought line with what was paid and what came, and the End sheet says the
cart goes on only on a cart afternoon with no lot bought."""
from dataclasses import replace

from gotobeds_app.api.views.cart import bought_line, cart_open
from gotobeds_app.api.views.end_slot import end_slot_view
from gotobeds_app.api.views.days.week import week_view
from gotobeds_app.api.views.sourcing import sourcing_view
from gotobeds_app.engine import EndSlot, Slot, Source, apply, new_game
from tests.api.seeded import seed
from tests.api.test_make_http import Maker, Save
from tests.sim_contract.lib import library

WORLD = library().world()


def _afternoon(day: int, **held: int):
    return replace(new_game(1, WORLD), day=day, slot=Slot.AFTERNOON, hours_left=4, stock=tuple(sorted(held.items())))


def _text(view) -> str:
    return "".join(s.text for s in view.spans)


def test_a_lot_lists_what_it_takes_with_the_words_and_what_the_shop_holds() -> None:
    views = {v.id: v for v in sourcing_view(_afternoon(2, sage=1), WORLD)}
    lot = views["carter_order"]
    assert lot.lot and lot.hours == 1 and lot.comes_with == "The carter"
    assert [(p.id, p.said, p.held) for p in lot.pays] == [
        ("bottled_stock", "bottle", 0), ("sleep_tea", "sleep tea", 0), ("salted_eel", "salted eel", 0), ("sage", "sage", 1),
        ("bog_myrtle", "bog myrtle", 0)]
    assert views["herb_bed"].lot is False and views["herb_bed"].pays == []


def test_buying_a_lot_says_what_was_paid_and_what_came() -> None:
    before = _afternoon(2, sage=1)
    command = Source("carter_order", "sage")
    line = bought_line(before, apply(before, command, WORLD), command, WORLD)
    assert [_text(v) for v in line] == ["Josiah takes your sage and hands down the salt."]
    other = Source("herb_bed")
    assert bought_line(before, apply(before, other, WORLD), other, WORLD) == []


def test_the_end_sheet_says_the_cart_goes_on_only_when_nothing_was_bought() -> None:
    state = _afternoon(2, sage=1)
    assert cart_open(state, WORLD)
    assert _text(end_slot_view(state, WORLD).cart) == "Josiah's cart goes on to Coldhythe without your order."
    assert end_slot_view(state, WORLD).lets_go
    assert end_slot_view(state, WORLD, cart_bought=True).cart is None
    assert end_slot_view(_afternoon(3), WORLD).cart is None


def test_the_strip_names_the_lots_goods_on_the_certain_days_only() -> None:
    def lots(today: int) -> dict[int, list[str]]:
        return {w.day.day: w.lots for w in week_view(replace(_afternoon(today), day=today), WORLD)}

    assert lots(2) == {2: ["Salt", "Spirits"], 3: [], 4: [], 5: [], 6: [], 7: [], 8: []}, "Friday (day 5) is past Tuesday's certain days"
    assert lots(3)[5] == ["Salt", "Spirits"]


def test_over_http_the_end_sheet_drops_the_cart_line_once_a_lot_is_bought(make_client: Maker) -> None:
    save = Save(make_client)
    save.promise_first()
    seed(save, lambda s: None if s.day >= 2 and s.slot is Slot.AFTERNOON else EndSlot())
    sheet = f"/api/saves/{save.id}/end-slot-preview"
    said = save.client.get(sheet).json()["cart"]["spans"]
    assert "".join(x["text"] for x in said) == "Josiah's cart goes on to Coldhythe without your order."
    assert save.send("source", {"sourcing": "herb_bed"}).status_code == 200
    assert save.client.get(sheet).json()["cart"] is not None
    sent = save.send("source", {"sourcing": "cart_spirits", "pays": "sage"})
    assert sent.status_code == 200, sent.text
    assert "".join(x["text"] for x in sent.json()["said"][0]["spans"]).startswith("Josiah takes your sage and hands down")
    assert save.client.get(sheet).json()["cart"] is None
