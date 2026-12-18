"""The simulator's sourcing check goes red when an offer shows other hours, another price or other stock than the
engine then gives, or lists a refusal the engine does not give, and stays quiet on the true listing."""

from dataclasses import replace

import pytest

from gotobeds_app.engine import (
    Coming, Next, Offer, Open, Slot, Source, State, WaitFor, World, apply, lots_on, new_game, offers, schedule,
)
from gotobeds_app.sim import play
from gotobeds_app.sim.sourcing import attempt_source
from gotobeds_app.sim.supply import check_supply, check_supply_dates
from tests.sim_contract.lib import bryony_at_the_counter, library
from tests.source_contract import build as sb
from tests.supply_contract.test_schedule import world as supply_world


def _cart_day() -> tuple[State, World]:
    world = library().world()
    state = replace(new_game(1, world), day=2, slot=Slot.AFTERNOON, hours_left=4)  # a Tuesday: the carter calls
    return state, world


def _lie(monkeypatch: pytest.MonkeyPatch, change: dict[str, object]) -> None:
    def lying(state: State, world: World) -> tuple[Offer, ...]:
        return tuple(replace(o, **change) if o.sourcing.id == "carter_order" else o for o in offers(state, world))
    monkeypatch.setattr("gotobeds_app.sim.sourcing.offers", lying)


def test_the_true_listing_is_quiet() -> None:
    state, world = _cart_day()
    after, found = attempt_source(state, Source("carter_order"), world)
    assert after is not None and after.held("salt") == 1 and found == []
    assert attempt_source(state, Source("herb_bed"), world)[1] == []


def _paid_two_ways() -> tuple[State, World, Offer, str]:
    """The cart day holding every want of a lot, so the listing's price is the first held and a named pays can differ."""
    state, world = _cart_day()
    lot = next(s for s in lots_on(world, state.day) if len(s.wants) > 1)
    held = replace(state, stock=tuple(sorted({*state.stock, *((w, 1) for w in lot.wants)})))
    shown = next(o for o in offers(held, world) if o.sourcing.id == lot.id)
    return held, world, shown, next(w for w in lot.wants if w != shown.takes)


def test_a_named_pays_is_held_to_what_it_names_not_to_the_listed_price() -> None:
    state, world, shown, other = _paid_two_ways()
    after, found = attempt_source(state, Source(shown.sourcing.id, other), world)
    assert after is not None and found == [] and after.held(other) == state.held(other) - 1


def test_a_named_pays_the_engine_does_not_take_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    state, world, shown, other = _paid_two_ways()
    def unpaid(s: State, command: Source, w: World) -> State:
        return apply(s, Source(command.sourcing), w)
    monkeypatch.setattr("gotobeds_app.sim.sourcing.apply", unpaid)
    assert attempt_source(state, Source(shown.sourcing.id, other), world)[1]


def test_a_refused_sourcing_listed_with_its_refusal_is_quiet() -> None:
    state, world = _cart_day()
    poor = replace(state, stock=tuple((k, n) for k, n in state.stock if k != "bottled_stock"))
    after, found = attempt_source(poor, Source("carter_order"), world)
    assert after is None and found == []


def test_other_hours_than_shown_go_red(monkeypatch: pytest.MonkeyPatch) -> None:
    state, world = _cart_day()
    cart = next(o.sourcing for o in offers(state, world) if o.sourcing.id == "carter_order")
    _lie(monkeypatch, {"sourcing": replace(cart, hours=3)})
    assert attempt_source(state, Source("carter_order"), world)[1]


def test_another_price_than_shown_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    state, world = _cart_day()
    _lie(monkeypatch, {"takes": "reed_salve"})
    assert attempt_source(state, Source("carter_order"), world)[1]


def test_other_stock_than_shown_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    state, world = _cart_day()
    _lie(monkeypatch, {"brings": (("salt", 3),)})
    assert attempt_source(state, Source("carter_order"), world)[1]


def _full_shelf() -> tuple[State, World]:
    """The cart day with sage and bog myrtle held at the herb shelf's cap, the bed's other plants under it."""
    state, world = _cart_day()
    return replace(state, stock=tuple(sorted({**dict(state.stock), "valerian": 1, "sage": 3, "bog_myrtle": 3}.items()))), world


def test_a_bed_cut_by_its_cap_as_shown_is_quiet() -> None:
    state, world = _full_shelf()
    after, found = attempt_source(state, Source("herb_bed"), world)
    assert after is not None and found == [] and after.held("comfrey") == 3 and after.held("angelica") == 3
    assert after.held("valerian") == 3 and after.held("sage") == 3 and after.held("bog_myrtle") == 3


def test_a_bed_shown_whole_when_its_cap_cuts_it_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    state, world = _full_shelf()
    bed = next(o.sourcing for o in offers(state, world) if o.sourcing.id == "herb_bed")
    def whole(s: State, w: World) -> tuple[Offer, ...]:
        return tuple(replace(o, brings=bed.brings) if o.sourcing.id == "herb_bed" else o for o in offers(s, w))
    monkeypatch.setattr("gotobeds_app.sim.sourcing.offers", whole)
    assert attempt_source(state, Source("herb_bed"), world)[1]


def test_a_listed_refusal_the_engine_does_not_give_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    state, world = _cart_day()
    _lie(monkeypatch, {"refused": "not_in_stock"})
    assert attempt_source(state, Source("carter_order"), world)[1]


def test_a_lying_listing_fails_a_seeded_run(monkeypatch: pytest.MonkeyPatch) -> None:
    def lying(state: State, world: World) -> tuple[Offer, ...]:
        return tuple(replace(o, sourcing=replace(o.sourcing, hours=o.sourcing.hours + 1)) for o in offers(state, world))
    monkeypatch.setattr("gotobeds_app.sim.sourcing.offers", lying)
    found = [f for seed in range(1, 12) for f in play(library(), seed, "random", 5).failures]
    assert found and {f.violation.invariant for f in found} == {"source_shown"}


def _bryony_here() -> tuple[State, World]:
    """Day 4, Bryony's first unguided visit at the counter (her day-one visit is the guided First, which offers nothing)."""
    return bryony_at_the_counter(4)


def test_a_forager_bringing_later_as_shown_is_quiet() -> None:
    state, world = _bryony_here()
    after, found = attempt_source(state, Source("bryony_sundew"), world)
    assert after is not None and found == [] and after.held("sundew") == state.held("sundew")
    assert len(after.coming) == len(state.coming) + 1


def test_a_forager_shown_bringing_on_another_day_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    state, world = _bryony_here()
    ask = next(o.sourcing for o in offers(state, world) if o.sourcing.id == "bryony_sundew")
    def lying(s: State, w: World) -> tuple[Offer, ...]:
        return tuple(replace(o, sourcing=replace(ask, arrives_in_days=1)) for o in offers(s, w))
    monkeypatch.setattr("gotobeds_app.sim.sourcing.offers", lying)
    assert attempt_source(state, Source("bryony_sundew"), world)[1]


def test_a_forager_day_passed_by_a_wait_holds_only_if_it_came() -> None:
    w = sb.forage_world()
    state = sb.until(sb.asked(w), w, 2)
    shown = schedule(state, w).certain
    after = apply(state, WaitFor("fri"), w)
    assert check_supply_dates(shown, after, w) == []
    assert check_supply_dates(shown, replace(after, coming=(Coming(3, "ask"),)), w)


def test_a_forager_asked_today_adds_her_basket_to_a_certain_day_without_breaking_what_was_shown() -> None:
    state, world = _bryony_here()
    after = apply(state, Source("bryony_sundew"), world)
    assert check_supply(state, after, Source("bryony_sundew"), world) == []
    lost = replace(after, coming=())
    assert check_supply_dates(schedule(after, world).certain, lost, world, after.coming[len(state.coming):])


def test_a_certain_day_changed_by_more_than_the_order_placed_goes_red() -> None:
    state, world = _bryony_here()
    after = apply(state, Source("bryony_sundew"), world)
    stray = replace(after, coming=(*after.coming, Coming(state.day + 1, "bryony_sundew")))
    twice = replace(after, coming=(*after.coming, *after.coming[len(state.coming):]))
    assert check_supply(state, stray, Source("bryony_sundew"), world)
    assert check_supply(state, twice, Source("bryony_sundew"), world)
    assert check_supply(state, after, Next(), world)  # the same basket with no order placed


def test_the_days_the_walk_takes_are_not_held_to_what_was_shown_before_it() -> None:
    w = supply_world()
    night = replace(new_game(1, w), day=2, slot=Slot.NIGHT)
    before, after = replace(night, workings=((2, "keeping"),) * 7), replace(night, workings=((2, "keeping"),) * 8)
    shown, walking = schedule(before, w).certain, schedule(after, w).certain
    assert shown[2].arrivals and check_supply_dates(shown, after, w) == []  # the carter's day 4, taken by the walk
    assert check_supply_dates(walking, after, w) == []
    planted = (*walking[:2], replace(walking[2], arrivals=shown[2].arrivals))
    assert check_supply_dates(planted, after, w)  # planted: goods shown after the walk was announced


def _held_back() -> tuple[State, World]:
    """Lettice's forgetting owed, the shop holding only the sage and bog myrtle it binds: the cart refuses the default payment."""
    world = library().world()
    ledger = (Open("lettice_forget", 51, outcome="lettice_forget_owed", forgets="lettice_brother"),)
    state = replace(new_game(1, world), day=47, slot=Slot.AFTERNOON, hours_left=4, ledger=ledger, stock=(("bog_myrtle", 1), ("sage", 1)))
    return state, world


def test_a_held_back_lot_is_quiet_when_a_payment_is_named_and_refused_when_not() -> None:
    state, world = _held_back()
    assert next(o for o in offers(state, world) if o.sourcing.id == "cart_ginger").refused == "held_for_promise"
    assert attempt_source(state, Source("cart_ginger"), world) == (None, [])
    after, found = attempt_source(state, Source("cart_ginger", "sage"), world)
    assert after is not None and found == [] and after.held("sage") == 0


def _only_the_owed_tea() -> tuple[State, World]:
    world = library().world()
    state = replace(new_game(1, world), day=47, slot=Slot.AFTERNOON, hours_left=4)
    ledger = (Open("bryony_gran_tired", 51, owes="sleep_tea", outcome="bryony_sleep_tea"),)
    return replace(state, ledger=ledger, stock=(("sleep_tea", 1),)), world


def test_a_lot_held_back_from_the_default_payment_is_accepted_for_a_named_one_and_refused_for_none() -> None:
    state, world = _only_the_owed_tea()
    cart = next(o for o in offers(state, world) if o.sourcing.id == "cart_ginger")
    assert cart.refused == "held_for_promise"
    after, found = attempt_source(state, Source("cart_ginger", "sleep_tea"), world)
    assert after is not None and found == []
    assert attempt_source(state, Source("cart_ginger"), world) == (None, [])
