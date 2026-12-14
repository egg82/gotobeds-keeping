"""The shipped herb bed under its per-plant cap of three: a fortnight of tending every afternoon holds three of every
plant, and no more."""
from dataclasses import replace

from gotobeds_app.engine import Slot, Source, State, World, apply, new_game

from tests.sim_contract.lib import library

PLANTS = ("valerian", "sage", "comfrey", "bog_myrtle", "angelica")


def _fortnight(world: World) -> State:
    """Fourteen afternoons of tending the bed."""
    state = replace(new_game(1, world), day=3, slot=Slot.AFTERNOON, hours_left=4)
    for _ in range(14):
        state = apply(replace(state, hours_left=4), Source("herb_bed"), world)
    return state


def test_the_shipped_bed_caps_each_plant_at_three() -> None:
    world = library().world()
    bed = next(s for s in world.content.sourcing if s.id == "herb_bed")
    assert bed.cap == 3 and tuple(x for x, _ in bed.brings) == PLANTS
    after = _fortnight(world)
    assert {x: after.held(x) for x in PLANTS} == dict.fromkeys(PLANTS, 3)
