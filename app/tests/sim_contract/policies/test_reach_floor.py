"""An aimed policy row's reach may not fall below its floor (`sim/policies/reach_floor.py`): it fails below it, for a row
with none and for a floor naming no row, is not checked over another count of seeds, and the shipped floor names every
aimed row and holds the shipped content's measured value of the careful player."""
from collections import Counter
from dataclasses import replace

from gotobeds_app.services import shipped
from gotobeds_app.sim.policies import Measured, load_policies, variants
from gotobeds_app.sim.policies.reach_floor import aimed_share, load_reach_floor, reach_failures
from gotobeds_app.sim.story.reach import Reach
from gotobeds_app.sim.violation import REACH_FLOOR

CAREFUL = next(p for p in load_policies() if p.name == "careful")


def _row(reached: int, runs: int = 10) -> Measured:
    return Measured(CAREFUL, "everyone_else", Reach(runs=runs, endings=Counter({"everyone_else": reached})), ())


def test_a_row_below_its_floor_fails_and_one_at_or_above_it_does_not():
    floor = (10, {"careful:everyone_else": 40.0})
    assert reach_failures([_row(4)], 10, floor) == [] and reach_failures([_row(7)], 10, floor) == []
    planted = reach_failures([_row(3)], 10, floor)
    assert [f.violation.invariant for f in planted] == [REACH_FLOOR] and "below its floor of 40.0" in planted[0].violation.detail


def test_a_row_with_no_floor_and_a_floor_naming_no_row_fail():
    details = [f.violation.detail for f in reach_failures([_row(4)], 10, (10, {"gone:x": 1.0}))]
    assert len(details) == 2 and "no floor" in details[0] and "gone:x" in details[1]


def test_a_run_of_other_seeds_is_not_checked():
    assert reach_failures([_row(0)], 11, (10, {"careful:everyone_else": 40.0})) == []


def test_the_shipped_floor_names_each_aimed_row_and_holds_the_careful_player_to_reaching_its_ending():
    seeds, floor = load_reach_floor()
    world = shipped().world()
    rows = {f"{p.name}:{aim}" for p in load_policies() if p.aims_at is not None for aim in variants(world, p)}
    assert floor.keys() == rows and seeds > 0 and floor["careful:everyone_else"] > 0
    assert aimed_share(replace(_row(5), reach=Reach(runs=20, endings=Counter({"everyone_else": 5})))) == 25.0
