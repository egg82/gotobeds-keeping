"""Holding a customer's visit past a day (`sim/branches/holds/late.py`): the steered run is played on a seed whose draw brings the
visit after the day, and the visit is served then."""
from gotobeds_app.sim.branches.check import SEED
from gotobeds_app.sim.branches.holds.late import AFTER, came_on, seed_after
from gotobeds_app.sim.branches.steer import steered
from gotobeds_app.sim.run import play, steps
from tests.sim_contract.lib import library

VISIT, DAY = "wilf_hands_festered_thumb", 54


def _served_on(seed: int, aims: tuple[tuple[str, str], ...]) -> int | None:
    world = library().world()
    run = play(library(), seed, "late", DAY + 20, using=steered(aims, walks=False), checked=False)
    return next((before.day for before, after in steps(run, world)
                 if after is not None and any(b == VISIT for b, _ in after.results) and not any(b == VISIT for b, _ in before.results)), None)


def test_a_visit_held_past_a_day_is_served_after_it() -> None:
    aims = ((VISIT, f"{AFTER}{DAY}"),)
    seed = seed_after(library().world(), aims, SEED)
    assert seed != SEED
    served = _served_on(seed, aims)
    assert served is not None and served > DAY


def test_the_first_seed_serves_it_before_the_day() -> None:
    """The control: without the hold, the check's own seed brings the visit before the day, so the test above can fail."""
    first = came_on(library().world(), SEED, VISIT)
    assert first is not None and first <= DAY
    served = _served_on(SEED, ())
    assert served is not None and served <= DAY
