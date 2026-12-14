"""The squeeze counts what the shipped herb bed will bring under its per-plant cap of three (`supply/squeeze.py`): with
three valerian held the bed brings no more, so four sleep-tea promises leaning on them are a squeeze, however little of
the other plants is held. The control holds one valerian, and the bed's valerian up to three covers three promises."""
from dataclasses import replace

from gotobeds_app.engine import Open, Slot, State, new_game
from gotobeds_app.engine.supply.squeeze import Squeeze, squeeze

from tests.sim_contract.lib import library

WORLD = library().world()
DUE = 13


def _holding(promises: int, **held: int) -> State:
    ledger = (Open("promise", DUE, "sleep_tea", "gave_tea"),
              *(Open(f"rival{i}", DUE, "sleep_tea", "gave_tea") for i in range(promises - 1)))
    state = replace(new_game(1, WORLD), day=10, slot=Slot.MORNING, ledger=ledger)
    return replace(state, stock=tuple(sorted({**dict(state.stock), **held}.items())))


def test_three_valerian_held_brings_no_more_so_four_promises_are_squeezed() -> None:
    full = _holding(4, valerian=3, sage=0, comfrey=0, bog_myrtle=0, angelica=0)
    assert squeeze(full, WORLD, "sleep_tea", DUE, "promise") == Squeeze("valerian", ("rival0", "rival1", "rival2"), 3, DUE)


def test_with_one_valerian_held_the_bed_s_valerian_covers_three() -> None:
    assert squeeze(_holding(3, valerian=1), WORLD, "sleep_tea", DUE, "promise") is None
