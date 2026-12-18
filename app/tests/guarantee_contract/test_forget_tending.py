"""The fork tends the herb bed again while the shop holds fewer of a plant than the owed forgetting binds (#1152): a
burning binds three bog myrtle and one sage, the bed brings one of each a tending."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Open, Slot, Source, counted, new_game
from gotobeds_app.engine.stock import put
from gotobeds_app.services import shipped
from gotobeds_app.sim.deadlines import work_needs
from gotobeds_app.sim.guarantee.fork import tools

LIB = shipped()
WORLD = LIB.world()
ENTRY = Open("tom_forget", due=177, forgets="tom_bryony")
NEED = work_needs(WORLD, ENTRY)


@pytest.mark.parametrize("stock, offered", [
    pytest.param((("bog_myrtle", 3), ("sage", 1)), False, id="all_held"),
    pytest.param((("bog_myrtle", 1), ("sage", 1)), True, marks=pytest.mark.xfail(
        strict=True, reason="#1152: the fork sources a plant only while the shop holds none of it"), id="myrtle_short"),
])
def test_the_bed_is_sourced_while_a_bound_plant_is_held_short_of_its_count(stock: tuple[tuple[str, int], ...], offered: bool) -> None:
    assert dict(counted(NEED)) == {"sage": 1, "bog_myrtle": 3}
    state = put(replace(new_game(1, WORLD), day=167, slot=Slot.AFTERNOON, ledger=(ENTRY,)), stock)
    assert (Source("herb_bed") in tools(state, LIB, WORLD, ENTRY, frozenset(NEED))) is offered
