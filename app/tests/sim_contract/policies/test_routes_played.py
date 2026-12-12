"""The sim plays Bryony's routes (docs/decisions/trade.md, "Bryony walks the route you pick"): a picking afternoon is
answered with a route the stock-ahead buyer picks by what the shop is short of (seeded, never fresh random, when nothing
is), the cart's buyer never takes a route for a lot, and every sim reader of a sourcing's `brings` asks `brings_on`, so a
plant out of its window is not counted. Day 115 is Wed 27 May (no sundew), 122 Wed 3 Jun, 192 Wed 12 Aug (no yarrow on the holt route, no coltsfoot)."""
from collections import Counter
from dataclasses import replace

from gotobeds_app.engine import Open, Slot, Source, State, new_game
from gotobeds_app.sim.deadlines import reachable
from gotobeds_app.sim.guarantee.fork import tools
from gotobeds_app.sim.players import source_for
from gotobeds_app.sim.players.stocking import buy, pick_route, stock_ahead
from tests.sim_contract.lib import library

LIBRARY = library()
WORLD = LIBRARY.world()
OUT_OF_SEASON, FIRST_SUNDEW, AUGUST = 115, 122, 192


def _afternoon(day: int, seed: int = 1) -> State:
    return replace(new_game(seed, WORLD), day=day, slot=Slot.AFTERNOON, hours_left=4)


def test_the_buyer_picks_the_route_bringing_what_it_is_short_of() -> None:
    state = _afternoon(AUGUST)
    assert pick_route(state, WORLD, Counter(sundew=2)) == Source("route_lode")
    assert pick_route(state, WORLD, Counter(peppermint=2)) == Source("route_drove")
    assert pick_route(state, WORLD, Counter(willow_bark=2)) == Source("route_holt")


def test_a_plant_out_of_its_window_is_not_shortness_the_route_could_fill() -> None:
    assert pick_route(_afternoon(AUGUST), WORLD, Counter(coltsfoot=9, sundew=1)) == Source("route_lode")


def test_with_nothing_short_the_pick_is_one_offered_route_and_the_same_for_the_same_state() -> None:
    picks = {pick_route(_afternoon(FIRST_SUNDEW, seed), WORLD, Counter()) for seed in range(8)}
    assert picks <= {Source(r) for r in ("route_holt", "route_drove", "route_lode")} and len(picks) > 1
    assert pick_route(_afternoon(FIRST_SUNDEW), WORLD, Counter()) == pick_route(_afternoon(FIRST_SUNDEW), WORLD, Counter())


def test_a_picking_afternoon_is_answered_with_a_route_and_the_cart_buyer_never_takes_one_for_a_lot() -> None:
    state = _afternoon(AUGUST)
    asked = stock_ahead(state, WORLD)
    assert isinstance(asked, Source) and asked.sourcing.startswith("route_")
    assert buy(state, WORLD, Counter(willow_bark=3, sundew=3, peppermint=3)) is None


def test_no_route_is_picked_on_a_day_with_no_picking() -> None:
    assert pick_route(_afternoon(OUT_OF_SEASON - 60), WORLD, Counter(sundew=2)) is None


def test_the_deadline_reach_counts_a_route_plant_only_inside_its_window() -> None:
    state = _afternoon(OUT_OF_SEASON)
    assert not reachable(state, WORLD, "sundew", OUT_OF_SEASON + 3)
    assert reachable(state, WORLD, "sundew", FIRST_SUNDEW + 1)


def test_the_player_never_sources_a_route_for_a_plant_it_does_not_bring_that_day() -> None:
    bedless = replace(WORLD, content=replace(WORLD.content, sourcing=tuple(s for s in WORLD.content.sourcing if s.id != "herb_bed")))
    assert source_for(_afternoon(AUGUST), bedless, set(), {"coltsfoot"}) is None
    assert source_for(_afternoon(AUGUST), bedless, set(), {"willow_bark"}) == Source("route_holt")


def test_the_guarantee_fork_offers_a_route_only_for_a_plant_it_brings_that_day() -> None:
    entry = Open(visit="x", due=AUGUST + 7)
    bare = replace(_afternoon(AUGUST), stock=())
    assert Source("route_holt") not in tools(bare, LIBRARY, WORLD, entry, frozenset({"yarrow"}))
    assert Source("route_holt") in tools(bare, LIBRARY, WORLD, entry, frozenset({"willow_bark"}))
