"""The squeeze counts an owed forgetting's herb-bed plants as a rival's (`supply/squeeze.py`): the burn spends them
(`Forgetting.binds`). Tom's bundle, its three bog myrtle bound as sage here (and its own sage unbound), takes three; with three sage held, the bed brings no more under
its cap, so a linctus promise behind it is short a sage. The control is the same bundle brought by its asker, which binds
nothing of the shop's."""
from dataclasses import replace

from gotobeds_app.content.forgettings import HearthForgetting
from gotobeds_app.engine import Open, Slot, State, World, new_game
from gotobeds_app.engine.supply.squeeze import Squeeze, squeeze
from gotobeds_app.minigames.forget.model import HerbsFrom

from tests.sim_contract.lib import library

SHIPPED = library().world()
DUE = 13
CASE = "tom_bryony"


def _sage_bundle(herbs_from: HerbsFrom) -> World:
    held = SHIPPED.forgettings[CASE]
    assert isinstance(held, HearthForgetting)
    case = held.case
    herbs = tuple(replace(h, ingredient="sage" if h.ingredient == "bog_myrtle" else None if h.ingredient == "sage" else h.ingredient)
                  for h in case.herbs)
    return replace(SHIPPED, forgettings={**SHIPPED.forgettings, CASE: HearthForgetting(replace(case, herbs=herbs,
                                                                                               herbs_from=herbs_from))})


def _owed(world: World) -> State:
    ledger = (Open("promise", DUE, "linctus", "gave_linctus"), Open("tom", DUE, outcome="tom_forget_owed", forgets=CASE))
    state = replace(new_game(1, world), day=10, slot=Slot.MORNING, ledger=ledger)
    return replace(state, stock=tuple(sorted({**dict(state.stock), "sage": 3, "honey": 1}.items())))


def test_an_owed_bundle_s_sage_squeezes_a_linctus_promise() -> None:
    world = _sage_bundle("shop")
    assert world.forgettings[CASE].binds == ("sage",) * 3
    assert squeeze(_owed(world), world, "linctus", DUE, "promise") == Squeeze("sage", ("tom",), 3, DUE)


def test_a_bundle_its_asker_brings_squeezes_nothing() -> None:
    world = _sage_bundle("asker")
    assert world.forgettings[CASE].binds == ()
    assert squeeze(_owed(world), world, "linctus", DUE, "promise") is None
