"""The herb bed keeps an afternoon the story does not fill for owed work that needs it (`supply/source.py`, `feeds_owed`):
a forgetting the shop supplies the herbs for, short of a plant its bundle binds, as much as a remedy short of an input.
Wilf's bundle binds a sage, held here, and two bog myrtle; owed on day 79 and due on 85, with one held after day 82, days 83 to 85 have no
beats, and their afternoons are the only way to the second."""
from dataclasses import replace

from gotobeds_app.engine import EndSlot, Open, Slot, State, apply, new_game

from tests.sim_contract.lib import library

SHIPPED = library().world()


def _owed(myrtle: int) -> State:
    ledger = (Open("wilf_forget", 85, outcome="wilf_forget_owed", forgets="wilf_agnes"),)
    state = replace(new_game(1, SHIPPED), day=83, slot=Slot.MORNING, ledger=ledger)
    return replace(state, stock=tuple(sorted({**dict(state.stock), "bog_myrtle": myrtle, "sage": 1}.items())))


def test_a_forgetting_short_of_myrtle_keeps_the_afternoon() -> None:
    assert SHIPPED.forgettings["wilf_agnes"].binds == ("sage", "bog_myrtle", "bog_myrtle")
    after = apply(_owed(1), EndSlot(), SHIPPED)
    assert (after.day, after.slot) == (83, Slot.AFTERNOON)


def test_with_both_held_the_afternoon_passes() -> None:
    after = apply(_owed(2), EndSlot(), SHIPPED)
    assert (after.day, after.slot) == (84, Slot.MORNING)
