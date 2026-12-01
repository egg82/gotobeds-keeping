"""The vignettes' repeat readout (`sim/sitting.py`, `Readout.repeats`): a player who sits an hour in every front-room
slot that offers it breaks no invariant, and the readout counts per season the waits sat and the ones that said a
vignette already said that season."""
from dataclasses import replace

from gotobeds_app.engine import Idle, Slot, State, Wait
from gotobeds_app.sim import play
from gotobeds_app.sim.main import plain_pools
from gotobeds_app.sim.readout import Readout
from gotobeds_app.sim.sitting import Sitter
from tests.sim_contract.lib import library

EARLY = 20
"""A day into the thaw: the run reaches the first year's first two seasons without playing the whole year."""


def test_the_sitter_sits_once_in_each_slot_that_offers_it_and_breaks_nothing():
    run = play(library(), 1, "sitter", EARLY, using=Sitter())
    assert run.failures == ()
    sits = [c for c in run.log if isinstance(c, Wait)]
    assert sits and set(run.readout.sat) == {"winter", "thaw"}
    assert sum(len(v) for v in run.readout.sat.values()) == len(sits)
    assert all(rep == 0 for _, rep in run.readout.repeats().values()), "the shipped bags come round slower than this"


def test_the_readout_counts_a_vignette_said_twice_in_one_season_as_a_repeat():
    world = library().world()
    idle = world.content.idle
    assert idle is not None
    tiny = Idle(idle.off_one_in, (idle.pool(False, None)[0], idle.pool(True, None)[0]), "draft")
    one = replace(world, content=replace(world.content, idle=tiny))
    state = State(seed=1, day=1, slot=Slot.AFTERNOON, hours_left=4, turn=0)
    readout = Readout()
    for _ in range(3):
        readout.record(state, replace(state, hours_left=3), one, Wait(1))
    assert readout.repeats() == {"winter": (3, 2)}


def test_the_pools_printed_beside_it_count_the_season_s_own_and_the_all_year_vignettes():
    idle = library().content.idle
    assert idle is not None
    pools = plain_pools(library())
    assert set(pools) == {s.id for s in library().calendar.seasons}
    assert pools["winter"] == sum(1 for v in idle.vignettes if not v.off and v.season in (None, "winter"))
