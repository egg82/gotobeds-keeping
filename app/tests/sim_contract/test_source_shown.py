"""The simulator's sourcing check goes red when an offer shows other hours, another price or other stock than the
engine then gives, or lists a refusal the engine does not give, and stays quiet on the true listing."""

from dataclasses import replace

import pytest

from gotobeds_app.engine import Offer, Slot, Source, State, World, new_game, offers
from gotobeds_app.sim import play
from gotobeds_app.sim.sourcing import attempt_source
from tests.sim_contract.lib import library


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
    assert after is not None and after.held("salt") == 2 and found == []
    assert attempt_source(state, Source("herb_bed"), world)[1] == []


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
    cart = next(o.sourcing for o in offers(state, world) if o.sourcing.id == "carter_order")
    _lie(monkeypatch, {"sourcing": replace(cart, brings=(("salt", 3),))})
    assert attempt_source(state, Source("carter_order"), world)[1]


def test_a_listed_refusal_the_engine_does_not_give_goes_red(monkeypatch: pytest.MonkeyPatch) -> None:
    state, world = _cart_day()
    _lie(monkeypatch, {"refused": "not_in_stock"})
    assert attempt_source(state, Source("carter_order"), world)[1]


def test_a_lying_listing_fails_a_seeded_run(monkeypatch: pytest.MonkeyPatch) -> None:
    def lying(state: State, world: World) -> tuple[Offer, ...]:
        return tuple(replace(o, sourcing=replace(o.sourcing, hours=o.sourcing.hours + 1)) for o in offers(state, world))
    monkeypatch.setattr("gotobeds_app.sim.sourcing.offers", lying)
    found = [f for seed in range(1, 6) for f in play(library(), seed, "random", 5).failures]
    assert found and {f.violation.invariant for f in found} == {"source_shown"}
