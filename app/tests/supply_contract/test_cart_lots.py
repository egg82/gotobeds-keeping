"""The cart's lots (`engine/supply/lots.py`): a lot is sourceable only on the day the rotation names it, a payment is the
one the player names, and the calendar lists only that day's goods."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Refused, Slot, Source, State, World, apply, arrivals_on, new_game, on_cart
from tests.sim_contract.lib import library


def _afternoon(day: int, **held: int) -> tuple[State, World]:
    world = library().world()
    state = replace(new_game(1, world), day=day, slot=Slot.AFTERNOON, hours_left=4, stock=tuple(held.items()))
    return state, world


def test_the_cart_lists_its_lots_on_its_days_and_none_on_others() -> None:
    world = library().world()
    assert on_cart(world, "carter", 2) == ("carter_order", "cart_spirits")
    assert on_cart(world, "carter", 3) == ()


def test_a_lot_brings_its_one_good_and_takes_the_payment_named() -> None:
    state, world = _afternoon(2, sage=1, bog_myrtle=1)
    after = apply(state, Source("carter_order", "bog_myrtle"), world)
    assert (after.held("salt"), after.held("bog_myrtle"), after.held("sage")) == (1, 0, 1)


def test_a_payment_the_lot_does_not_want_or_the_shop_lacks_is_refused() -> None:
    state, world = _afternoon(2, sage=1)
    with pytest.raises(Refused, match="not_wanted"):
        apply(state, Source("carter_order", "valerian"), world)
    with pytest.raises(Refused, match="not_in_stock"):
        apply(state, Source("carter_order", "bog_myrtle"), world)


def test_a_lot_is_bought_once_a_day_and_the_herb_bed_s_tending_is_recorded_beside_it() -> None:
    state, world = _afternoon(2, sage=3)
    after = apply(state, Source("cart_spirits", "sage"), world)
    assert after.bought == (("cart_spirits", 2),)
    with pytest.raises(Refused, match="already_bought"):
        apply(after, Source("cart_spirits", "sage"), world)
    assert apply(after, Source("carter_order", "sage"), world).bought == (("cart_spirits", 2), ("carter_order", 2))
    assert apply(after, Source("herb_bed"), world).bought == (*after.bought, ("herb_bed", 2))
    assert apply(replace(after, day=12), Source("cart_spirits", "sage"), world).bought[-1] == ("cart_spirits", 12)


def test_only_the_days_lot_goods_are_listed_as_arrivals() -> None:
    world = library().world()
    carter = [a for a in arrivals_on(world, 2) if a.by == "event"]
    assert [a.ingredients for a in carter] == [("salt", "spirits")]
