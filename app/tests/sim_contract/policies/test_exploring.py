"""The exploring player (`sim/players/exploring.py`): across consecutive seeds every remedy of a diagnosis is the one served,
and a clue is seen from its seed's day; played, a seed that turns to the sleep tea serves Josiah's fog cough with it."""

from gotobeds_app.engine import Serve
from gotobeds_app.sim.players.exploring import answer
from tests.sim_contract.lib import library

LIBRARY = library()
WORLD = LIBRARY.world()
FOG = "josiah_fog_cough"
def test_consecutive_seeds_serve_each_remedy_of_a_diagnosis():
    case = LIBRARY.cases[FOG]
    served = {answer(LIBRARY, WORLD, seed, Serve(FOG, "x", "y")).remedy for seed in range(1, len(case.remedies) + 1)}
    assert served == {r.id for r in case.remedies}
    tea = next(s for s in range(1, 4) if answer(LIBRARY, WORLD, s, Serve(FOG, "x", "y")).remedy == "bed_tea")
    assert answer(LIBRARY, WORLD, tea, Serve(FOG, "x", "y")).condition == "cold_coming"
