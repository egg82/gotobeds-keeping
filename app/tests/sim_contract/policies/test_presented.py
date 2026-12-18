"""Which lots a plant held for a forgetting presents a choice on, in the cart readout (`sim/guarantee/trades.py`, `around.py`): the
choice is put only when no route goes around it."""
from gotobeds_app.engine import Open, State
from gotobeds_app.engine.state import replace as state_with
from gotobeds_app.engine.supply.needs import held_for
from gotobeds_app.engine.supply.source import offers
from gotobeds_app.sim import play
from gotobeds_app.sim.guarantee.trades import Trades
from gotobeds_app.sim.players.stocking import cart_afternoon
from gotobeds_app.sim.policies.runs import policy_player
from gotobeds_app.sim.run import steps
from tests.sim_contract.policies.test_paying import CART, LIB, POLICIES, WORLD, bought_lot, holding, pinned


def _forgetting(state: State) -> State:
    return state_with(state, ledger=(Open("lettice_forget", state.day, forgets="lettice_brother"),))


def test_a_plant_held_for_a_forgetting_is_presented_when_no_route_goes_around_it() -> None:
    trades = Trades()
    state = pinned(_forgetting(holding(CART, bog_myrtle=1)))
    assert held_for(state, WORLD, "bog_myrtle") and any(o.refused == "held_for_promise" for o in offers(state, WORLD))
    bought_lot(trades, state, None)
    assert trades.squeezes(WORLD)["held:bog_myrtle"] == "bound" and trades.settled(WORLD)["held:bog_myrtle"] == "let_go"


def test_a_plant_held_for_a_forgetting_reads_around_when_the_herb_bed_brings_it_in_time() -> None:
    trades = Trades()
    state = _forgetting(holding(CART, bog_myrtle=1))
    assert any(o.refused == "held_for_promise" for o in offers(state, WORLD)) and any(o.sourcing.supply.kind == "herb_bed" and o.refused is None for o in offers(state, WORLD))
    bought_lot(trades, state, None)
    assert trades.squeezes(WORLD)["held:bog_myrtle"] == "around"


def test_the_seed_5_afternoon_the_myrtle_was_held_for_a_forgetting_reads_around_with_the_bed_offered() -> None:
    run = play(LIB, 5, "yes_to_everything", 50, using=policy_player(WORLD, POLICIES["yes_to_everything"], None, 5), checked=False)
    state = next(b for b, a in steps(run, WORLD) if a is not None and b.day == 44 and cart_afternoon(b, WORLD) and any(
        o.refused == "held_for_promise" for o in offers(b, WORLD)))
    assert [o.visit for o in held_for(state, WORLD, "bog_myrtle")] == ["lettice_forget"]
    assert any(o.sourcing.supply.kind == "herb_bed" and o.refused is None for o in offers(state, WORLD))
    trades = Trades()
    trades.reach(state, WORLD)
    assert trades.squeezes(WORLD)["held:bog_myrtle"] == "around"
