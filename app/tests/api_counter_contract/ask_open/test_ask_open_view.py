"""A scene at the counter whose visitor can still be asked for something (`CounterView.ask_open`, #1228): Bryony's fen stop
holds that decision while the sundew can be asked for, and none once it is asked, when nothing can pay for it, or once she is let go."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.services import shipped

WORLD = shipped().world()
STOP = "bryony_fen_stop"
RESULTS = (("wat_teaches_calling", "browband_called"), ("wilf_eels", "traded"))


def stop(*stock: tuple[str, int]) -> engine.State:
    state = replace(engine.new_game(2, WORLD), day=261, slot=engine.Slot.AFTERNOON, hours_left=engine.SLOT_HOURS[engine.Slot.AFTERNOON],
                    results=RESULTS, stock=stock)
    assert engine.counter(state, WORLD) == STOP
    return state


def ask_open(state: engine.State) -> bool:
    view = counter_view(state, WORLD)
    assert view is not None
    return view.ask_open


def test_the_stop_holds_the_ask_while_the_sundew_can_be_asked_for() -> None:
    assert ask_open(stop(("sleep_tea", 1)))


def test_the_ask_is_closed_once_it_is_made() -> None:
    asked = engine.apply(stop(("sleep_tea", 1)), engine.Source("bryony_sundew"), WORLD)
    assert engine.counter(asked, WORLD) == STOP and not ask_open(asked)


def test_the_ask_is_closed_when_nothing_in_the_shop_can_pay_for_it() -> None:
    state = stop()
    with pytest.raises(engine.Refused):
        engine.apply(state, engine.Source("bryony_sundew"), WORLD)
    assert not ask_open(state)


def test_letting_her_go_closes_the_ask() -> None:
    state = stop(("sleep_tea", 1))
    gone = engine.apply(state, engine.Next(), WORLD)
    assert engine.counter(gone, WORLD) != STOP and not [s for s in engine.sourceable(gone, WORLD) if s.supply.kind == "forage"]
    with pytest.raises(engine.Refused, match="not_today"):
        engine.apply(gone, engine.Source("bryony_sundew"), WORLD)

