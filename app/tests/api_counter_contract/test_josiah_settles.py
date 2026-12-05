"""Josiah's cart settles on Go on (docs/decisions/trade.md, "A standing arrangement settles on Go on"): his counter
offers no choice, and `next` brings the salt in."""
from typing import Any

from .play import Maker
from .test_counter_day_one import night


def josiah_at_the_counter(make_client: Maker):
    play = night(make_client)
    for kind, payload in (("trade", {"visit": "wilf_eels"}), ("next", {}), ("end_slot", {})):
        assert play.send(kind, payload).status_code == 200
    return play


def held(state: Any, item: str) -> int:
    return next((s["count"] for s in state["stock"] if s["id"] == item), 0)


def test_his_trade_offers_no_take_and_shows_the_salt_coming_in_at_no_hours(make_client: Maker):
    counter = josiah_at_the_counter(make_client).state().json()["counter"]
    trade = counter["trade"]
    assert (counter["beat"], trade["settles"], trade["takeable"], trade["hours"]) == ("josiah_cart", True, False, 0)
    salt = next(h for h in trade["holdings"] if h["id"] == "salt")
    assert (salt["held_now"], salt["held_after"]) == (0, 1)


def test_go_on_brings_the_salt_and_takes_the_bottles(make_client: Maker):
    play = josiah_at_the_counter(make_client)
    before = play.state().json()
    after = play.send("next").json()["state"]
    assert (held(after, "salt"), held(after, "bottled_stock")) == (1, held(before, "bottled_stock") - 1)
    assert after["hours_left"] == before["hours_left"]
