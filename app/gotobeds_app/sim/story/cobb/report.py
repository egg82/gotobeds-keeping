"""The Cobb again-list readout the sweep prints per run (`again.py` counts it)."""

import logging

from gotobeds_app import logs
from gotobeds_app.engine import World

from ...run import Run

LOG = logging.getLogger("gotobeds.sim")


def print_cobb_again(run: Run, world: World) -> None:
    """How often the run's Cobb visits went past the end of a stage's again-list (`story/cobb/again.py`): per stage with a
    list, its showings and the ones past the end, which say the last again-scene again. A readout, never a failure."""
    law = world.content.assessor
    out = run.readout.cobb_again
    stages = [s.id for s in law.stages if s.again] if law is not None else []
    logs.info(LOG, "sim.cobb_again", seed=run.seed, player=run.player,
              **{f"{k}_{n}": getattr(out, n)[k] for k in stages for n in ("shown", "repeated")})
