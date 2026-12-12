"""The stock-ahead buyer every seeded player asks first on a cart afternoon (`players/stocking.py`), and the cart readout
(`trades.py`)."""
from gotobeds_app.engine import Source, lots_on
from gotobeds_app.sim import play
from gotobeds_app.sim.run import steps
from gotobeds_app.sim.players.stocking import cart_afternoon, goal, lacking, stock_ahead
from tests.sim_contract.lib import library

LIB = library()
WORLD = LIB.world()
RUN = play(LIB, 1, "diligent", 120, checked=False)
CART = [b for b, a in steps(RUN, WORLD) if a is not None and cart_afternoon(b, WORLD) and lots_on(WORLD, b.day)]


def test_the_day_the_cart_is_held_as_shipped_is_not_bought_on() -> None:
    held = next(b for b, _ in steps(RUN, WORLD) if b.day == 2)
    assert CART and lots_on(WORLD, 2) and not cart_afternoon(held, WORLD) and 2 not in RUN.readout.trades.carter_days
    assert min(RUN.readout.trades.carter_days) > 2


def test_with_nothing_owed_it_still_buys_what_the_coming_days_will_want() -> None:
    quiet = next(b for b in CART if not any(o.owes is not None for o in b.ledger) and goal(b, WORLD))
    assert not lacking(quiet, WORLD)
    assert any(isinstance(stock_ahead(b, WORLD), Source) and not lacking(b, WORLD) for b in CART)


def test_the_readout_counts_the_lots_bought_on_the_days_the_cart_came() -> None:
    trades = RUN.readout.trades
    assert trades.carter_days and trades.bought >= len(trades.traded_days) > 0
    assert trades.traded_days <= trades.carter_days
