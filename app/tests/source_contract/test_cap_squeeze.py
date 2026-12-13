"""The squeeze counts what the shipped herb bed will bring under its cap of eight (`supply/squeeze.py`): a shelf full of
the bed's plants gets no more valerian from it, so two sleep-tea promises leaning on the one valerian held are a
squeeze. The control holds the same valerian with room on the shelf, and the bed's daily valerian covers both."""
from dataclasses import replace

from gotobeds_app.engine import Open, Slot, State, new_game
from gotobeds_app.engine.supply.squeeze import Squeeze, squeeze

from tests.sim_contract.lib import library

WORLD = library().world()
DUE = 13


def _holding(**held: int) -> State:
    ledger = (Open("promise", DUE, "sleep_tea", "gave_tea"), Open("rival", DUE, "sleep_tea", "gave_tea"))
    state = replace(new_game(1, WORLD), day=10, slot=Slot.MORNING, ledger=ledger)
    return replace(state, stock=tuple(sorted({**dict(state.stock), **held}.items())))


def test_a_full_shelf_brings_no_valerian_so_the_one_held_is_squeezed() -> None:
    full = _holding(valerian=1, sage=2, comfrey=2, bog_myrtle=2, angelica=1)
    assert squeeze(full, WORLD, "sleep_tea", DUE, "promise") == Squeeze("valerian", ("rival",), 1, DUE)


def test_with_room_on_the_shelf_the_bed_s_valerian_covers_both() -> None:
    assert squeeze(_holding(valerian=1), WORLD, "sleep_tea", DUE, "promise") is None
