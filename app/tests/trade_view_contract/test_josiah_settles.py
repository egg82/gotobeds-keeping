"""Josiah's day-2 cart visit settles as he goes (docs/decisions/trade.md, "A standing arrangement settles on Go on"): Go
on brings the salt in and sends the bottles to his cart, at no hours, and with none bottled the salt still comes."""
from dataclasses import replace


from gotobeds_app import engine
from gotobeds_app.services import shipped

WORLD = shipped().world()
VISIT = next(v for v in WORLD.content.visits if v.id == "josiah_cart")


def holding(state: engine.State, item: str, n: int) -> engine.State:
    """`state` holding exactly `n` of `item`."""
    return replace(state, stock=tuple(sorted([(k, c) for k, c in state.stock if k != item] + ([(item, n)] if n else []))))


def at_josiah() -> engine.State:
    state = engine.replay(1, (engine.Next(), engine.EndSlot(), engine.EndSlot(), engine.Trade("wilf_eels"), engine.EndSlot()), WORLD)
    assert engine.counter(state, WORLD) == "josiah_cart"
    return state


def test_the_field_is_on_the_visit_and_its_trade_still_offers_what_it_did() -> None:
    assert (VISIT.settles, VISIT.offers, VISIT.wants) == (True, ("salt",), ("bottled_stock",))


def test_go_on_takes_a_bottled_remedy_and_brings_the_salt_at_no_hours() -> None:
    state = holding(at_josiah(), "bottled_stock", 2)
    after = engine.apply(state, engine.Next(), WORLD)
    assert (after.held("bottled_stock"), after.held("salt")) == (1, state.held("salt") + 1)
    assert after.results[-1] == ("josiah_cart", "traded") and after.hours_left == state.hours_left


def test_go_on_without_bottles_still_brings_the_salt_and_records_left() -> None:
    state = holding(at_josiah(), "bottled_stock", 0)
    after = engine.apply(state, engine.Next(), WORLD)
    assert after.held("salt") == state.held("salt") + 1
    assert after.results[-1] == ("josiah_cart", "left")


def test_the_stock_moves_as_the_trade_command_moves_it() -> None:
    state = holding(at_josiah(), "bottled_stock", 1)
    assert engine.apply(state, engine.Next(), WORLD).stock == engine.apply(state, engine.Trade("josiah_cart"), WORLD).stock


def test_a_trade_that_does_not_settle_is_let_go_with_nothing_moved() -> None:
    state = engine.replay(1, (engine.Next(), engine.EndSlot(), engine.EndSlot()), WORLD)
    assert engine.counter(state, WORLD) == "wilf_eels"
    state = holding(state, "reed_salve", 1)
    assert engine.apply(state, engine.Next(), WORLD).stock == state.stock

