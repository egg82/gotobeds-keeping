"""One shipped run in which two of Cobb's visits fell on unplayed days and were told on the same played morning
(#478): the checked run is clean, and that morning tells one stage."""

from gotobeds_app.engine.marsh.assessor import riders
from gotobeds_app.sim import play
from tests.sim_contract.lib import library


def test_seed_25_day_261_tells_one_stage_and_the_run_is_clean() -> None:
    world = library().world()
    run = play(library(), 25, "random", 263)
    assert run.failures == ()
    stages = {s.scene for s in world.content.assessor.stages}
    assert len(stages & set(riders(run.state, world, 261))) == 1
