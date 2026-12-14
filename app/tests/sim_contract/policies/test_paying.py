"""What a policy pays a lot with (`players/paying.py`): each stocking policy names a strategy, and a Source it issues carries
the `pays` the strategy picks; the policy that delays sets no owed remedy aside before its due day; the cart readout says
for each designed squeeze whether it bound (`guarantee/trades.py`)."""
import json
import logging
import random
from pathlib import Path
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, Open, Refused, Source, State, World, apply, lots_on
from gotobeds_app.engine.supply.needs import held_for
from gotobeds_app.engine.state import replace as state_with
from gotobeds_app.sim import play
from gotobeds_app.sim.guarantee.pays import policy_rows, run_fields
from gotobeds_app.sim.guarantee.trades import Trades
from gotobeds_app.sim.players import working_player
from gotobeds_app.sim.players.paying import STRATEGIES, paying, pays_with
from gotobeds_app.sim.players.stocking import cart_afternoon
from gotobeds_app.sim.policies import Measured, load_policies
from gotobeds_app.sim.policies.runs import policy_player
from gotobeds_app.sim.report import print_reach
from gotobeds_app.sim.run import steps
from gotobeds_app.sim.story.reach import Reach
from tests.sim_contract.lib import library

LIB = library()
WORLD = LIB.world()
POLICIES = {p.name: p for p in load_policies()}
RUN = play(LIB, 1, "diligent", 120, checked=False)
CART = next(b for b, a in steps(RUN, WORLD) if a is not None and cart_afternoon(b, WORLD) and lots_on(WORLD, b.day))
LOT = next(s for s in lots_on(WORLD, CART.day) if s.wants)


def _issuing(command: Command):
    def player(state: State, library: Library, world: World, rng: random.Random) -> Command:
        return command
    return player


def holding(state: State, **items: int) -> State:
    return state_with(state, stock=tuple(sorted(items.items())), ledger=(), bought=())


def _owing(state: State, remedy: str, aside: bool = False) -> State:
    return state_with(state, ledger=(Open("owing_visit", state.day + 3, owes=remedy, set_aside=aside),))


def pinned(state: State) -> State:
    """`state` with one hour left and every promise due today: the lot can be bought, and nothing after it can restore what pays it."""
    return state_with(state, hours_left=1, ledger=tuple(replace(o, due=state.day) for o in state.ledger))


def test_the_strategies_are_named() -> None:
    assert STRATEGIES == ("fodder_first", "remedy_first", "protects_owed")


def test_fodder_first_pays_with_the_herb_even_when_a_remedy_is_held() -> None:
    state = holding(CART, sage=1, sleep_tea=1)
    assert pays_with(state, WORLD, LOT, "fodder_first") == "sage"


def test_remedy_first_keeps_the_herb_and_pays_with_a_remedy() -> None:
    state = holding(CART, sage=1, sleep_tea=1)
    assert pays_with(state, WORLD, LOT, "remedy_first") == "sleep_tea"


def test_remedy_first_pays_with_the_herb_when_it_holds_no_remedy() -> None:
    assert pays_with(holding(CART, sage=1), WORLD, LOT, "remedy_first") == "sage"


def test_protects_owed_pays_with_a_remedy_nobody_is_owed() -> None:
    state = _owing(holding(CART, sage=1, sleep_tea=1, bottled_stock=1), "sleep_tea")
    assert pays_with(state, WORLD, LOT, "protects_owed") == "bottled_stock"


def test_protects_owed_gives_up_the_herb_before_the_owed_remedy() -> None:
    state = _owing(holding(CART, sage=1, sleep_tea=1), "sleep_tea")
    assert pays_with(state, WORLD, LOT, "protects_owed") == "sage"
    assert pays_with(state, WORLD, LOT, "remedy_first") == "sage", "the label says the tea is held for the commission"


def test_a_remedy_already_set_aside_is_not_held_so_nothing_is_protected_for_it() -> None:
    state = _owing(holding(CART, sleep_tea=2), "sleep_tea")
    assert pays_with(state, WORLD, LOT, "protects_owed") == "sleep_tea"


def test_a_unit_beyond_what_is_owed_is_free_to_pay_with() -> None:
    state = _owing(holding(CART, sleep_tea=2, sage=1), "sleep_tea")
    assert pays_with(state, WORLD, LOT, "protects_owed") == "sleep_tea"


def test_with_nothing_to_choose_between_it_names_no_pays() -> None:
    assert pays_with(holding(CART), WORLD, LOT, "fodder_first") is None


def test_the_wrapper_sets_pays_on_the_source_its_player_issues_and_the_engine_takes_it() -> None:
    state = holding(CART, sage=1, sleep_tea=1)
    for strategy, paid in (("fodder_first", "sage"), ("remedy_first", "sleep_tea")):
        command = paying(_issuing(Source(LOT.id)), strategy)(state, LIB, WORLD, random.Random(1))
        assert command == Source(LOT.id, paid)
        assert apply(state, command, WORLD).held(paid) == 0


def test_a_player_that_names_a_payment_never_names_one_the_lot_labels_held_for_a_promise() -> None:
    state = _owing(holding(CART, sleep_tea=1), "sleep_tea")
    assert held_for(state, WORLD, "sleep_tea")
    for strategy in STRATEGIES:
        command = paying(_issuing(Source(LOT.id)), strategy)(state, LIB, WORLD, random.Random(1))
        assert command == Source(LOT.id) and pays_with(state, WORLD, LOT, strategy) is None
        with pytest.raises(Refused, match="held_for_promise"):
            apply(state, command, WORLD)


def test_a_player_that_names_a_payment_skips_a_held_want_labelled_held_for_when_another_is_held() -> None:
    state = _owing(holding(CART, sleep_tea=1, sage=1), "sleep_tea")
    for strategy in STRATEGIES:
        assert pays_with(state, WORLD, LOT, strategy) == "sage"
        assert paying(_issuing(Source(LOT.id)), strategy)(state, LIB, WORLD, random.Random(1)) == Source(LOT.id, "sage")


def test_the_wrapper_leaves_every_other_command_and_a_sourcing_that_wants_nothing_alone() -> None:
    bed = next(s for s in WORLD.content.sourcing if s.supply.kind == "herb_bed")
    state = holding(CART, sage=1)
    assert paying(_issuing(Source(bed.id)), "fodder_first")(state, LIB, WORLD, random.Random(1)) == Source(bed.id)


def test_a_policy_names_its_strategy_in_data_and_an_unknown_one_is_refused(tmp_path: Path) -> None:
    assert POLICIES["works_hard"].pays in STRATEGIES
    path = tmp_path / "policies.json"
    path.write_text(json.dumps({"policies": [{"name": "x", "pays": "whatever"}]}))
    with pytest.raises(ValueError, match="pays"):
        load_policies(path)


def test_every_strategy_is_taken_by_some_policy_and_every_stocking_player_names_one() -> None:
    named = {p.pays for p in POLICIES.values()}
    assert set(STRATEGIES) <= named
    assert all(p.pays in STRATEGIES for p in POLICIES.values() if p.player is not None or p.stocks)


def test_a_policy_that_pays_by_strategy_issues_sources_that_carry_it() -> None:
    policy = replace(POLICIES["yes_to_everything"], pays="remedy_first")
    run = play(LIB, 1, "paid", 60, using=policy_player(WORLD, policy, None, 1), checked=False)
    paid = [c for c in run.log if isinstance(c, Source) and next(s for s in WORLD.content.sourcing if s.id == c.sourcing).wants]
    assert paid and all(c.pays is not None for c in paid)


def _delayer(state: State, player_delays: bool) -> object:
    return working_player(state, LIB, WORLD, random.Random(1), obliging=False, delays=player_delays)


def test_the_policy_that_delays_sets_nothing_aside_before_the_due_day() -> None:
    held = state_with(CART, stock=(("sleep_tea", 1),), ledger=(Open("owing_visit", CART.day + 3, owes="sleep_tea"),))
    assert _delayer(held, False).__class__.__name__ == "SetAside"
    assert _delayer(held, True).__class__.__name__ != "SetAside"
    due = state_with(held, ledger=(Open("owing_visit", CART.day, owes="sleep_tea"),))
    assert _delayer(due, True).__class__.__name__ == "SetAside"


def test_the_policies_that_delay_pay_by_each_strategy_once() -> None:
    delayers = [p for p in POLICIES.values() if p.delays]
    assert sorted(str(p.pays) for p in delayers) == sorted(STRATEGIES)


def test_the_delaying_variants_differ_from_puts_it_off_only_in_what_they_pay_with() -> None:
    base = POLICIES["puts_it_off"]
    for name, pays in (("puts_it_off_and_pays_in_herbs", "fodder_first"), ("puts_it_off_but_keeps_the_owed", "protects_owed")):
        assert replace(POLICIES[name], name=base.name, pays=base.pays, about=base.about) == base
        assert POLICIES[name].pays == pays


def bought_lot(trades: Trades, before: State, pays: str | None) -> None:
    trades.reach(before, WORLD)
    trades.record(before, Source(LOT.id, pays), WORLD)


def test_the_readout_says_never_met_when_no_lot_was_bought_with_an_owed_remedy_in_stock() -> None:
    trades = Trades()
    bought_lot(trades, holding(CART, sage=1), "sage")
    assert trades.squeezes(WORLD)["owed:sleep_tea"] == "never"


def test_the_readout_says_paid_around_when_the_owed_remedy_was_kept() -> None:
    trades = Trades()
    bought_lot(trades, _owing(holding(CART, sage=1, sleep_tea=1), "sleep_tea"), "sage")
    assert trades.squeezes(WORLD)["owed:sleep_tea"] == "around"


def test_the_readout_says_bound_when_the_lot_is_held_back_for_the_owed_remedy_and_it_paid_the_lot() -> None:
    trades = Trades()
    bought_lot(trades, pinned(_owing(holding(CART, sleep_tea=1), "sleep_tea")), "sleep_tea")
    assert trades.squeezes(WORLD)["owed:sleep_tea"] == "bound" and trades.settled(WORLD)["owed:sleep_tea"] == "paid"


def test_the_readout_says_bound_when_the_choice_was_put_and_the_lot_let_go() -> None:
    trades = Trades()
    bought_lot(trades, pinned(_owing(holding(CART, sleep_tea=1), "sleep_tea")), None)
    assert trades.squeezes(WORLD)["owed:sleep_tea"] == "bound" and trades.settled(WORLD)["owed:sleep_tea"] == "let_go"


def test_the_readout_says_around_when_another_want_was_held_though_the_owed_remedy_paid() -> None:
    trades = Trades()
    bought_lot(trades, _owing(holding(CART, sage=1, sleep_tea=1), "sleep_tea"), "sleep_tea")
    assert trades.squeezes(WORLD)["owed:sleep_tea"] == "around" and "owed:sleep_tea" not in trades.settled(WORLD)


def test_the_readout_counts_what_paid_each_lot() -> None:
    trades = Trades()
    bought_lot(trades, holding(CART, sage=1), "sage")
    bought_lot(trades, holding(CART, sleep_tea=1), None)
    assert trades.paid == [("sage", LOT.id), ("sleep_tea", LOT.id)]


def test_the_squeezes_are_read_from_the_content_not_named_in_the_readout() -> None:
    keys = set(Trades().squeezes(WORLD))
    assert "owed:sleep_tea" in keys and "trade:amos_honey_winter" in keys
    assert not {"owed:bottled_stock", "owed:salted_eel", "trade:josiah_cart"} & keys, "nothing owes them; Josiah settles before any cart"
    assert not any(k.startswith("owed:") and k.split(":")[1] in {h for s in WORLD.content.sourcing
                                                                 if s.supply.kind == "herb_bed" for h, _ in s.brings} for k in keys)


PUTS_IT_OFF = play(LIB, 1, "puts_it_off", 60, using=policy_player(WORLD, POLICIES["puts_it_off"], None, 1), checked=False)
SAME_BUT_PROTECTED = play(LIB, 1, "protected", 60, using=policy_player(WORLD, replace(POLICIES["puts_it_off"], pays="protects_owed"), None, 1),
                          checked=False)


def test_the_delaying_policy_is_refused_the_lot_over_the_owed_tea_but_a_remake_in_time_goes_around() -> None:
    trades = PUTS_IT_OFF.readout.trades
    assert trades.squeezes(WORLD)["owed:sleep_tea"] == "around" and "owed:sleep_tea" not in trades.settled(WORLD)
    assert not any(paid == "sleep_tea" for paid, _ in trades.paid)


def test_a_player_lets_the_lot_go_rather_than_pay_with_the_only_owed_unit() -> None:
    state = _owing(holding(CART, sleep_tea=1), "sleep_tea")
    for strategy in ("protects_owed", "remedy_first"):
        assert paying(_issuing(Source(LOT.id)), strategy)(state, LIB, WORLD, random.Random(1)) == Source(LOT.id)


def test_the_same_run_reads_the_same_when_it_protects_the_owed_tea() -> None:
    assert SAME_BUT_PROTECTED.readout.trades.squeezes(WORLD)["owed:sleep_tea"] == "around"


def test_a_run_s_fields_name_its_lots_and_each_squeeze() -> None:
    fields = run_fields(PUTS_IT_OFF.readout.trades, WORLD)
    assert fields["lots"] == PUTS_IT_OFF.readout.trades.bought and fields["squeeze_owed_sleep_tea"] == "around" and fields["squeeze_held_bog_myrtle"] == "around"
    assert fields["squeeze_trade_amos_honey_winter"] in {"bound", "around", "never"}


def test_a_policy_s_rows_count_the_runs_each_squeeze_bound_in() -> None:
    bound = Trades()
    bought_lot(bound, pinned(_owing(holding(CART, sleep_tea=1), "sleep_tea")), None)
    rows = policy_rows([bound, Trades()], WORLD)
    tea = next(r for r in rows if r.get("squeeze") == "owed:sleep_tea")
    assert (tea["bound"], tea["let_go"], tea["paid"], tea["around"], tea["never"]) == (1, 1, 0, 0, 1) and rows[0]["runs"] == 2


def test_a_coverage_walker_is_left_out_of_the_squeeze_readouts(caplog: pytest.LogCaptureFixture) -> None:
    assert [p.name for p in load_policies() if p.coverage] == ["lets_bryony_down", "misreads_the_symptom"]
    reach = Reach()
    reach.trades.append(Trades())
    for policy in (POLICIES["lets_bryony_down"], POLICIES["careful"]):
        caplog.clear()
        with caplog.at_level(logging.INFO, logger="gotobeds.sim"):
            print_reach(Measured(policy, None, reach, ()), WORLD)
        rows = [r.getMessage() for r in caplog.records if r.getMessage().startswith("sim.pays")]
        assert bool(rows) == (not policy.coverage)
