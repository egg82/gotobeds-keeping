"""The route floor's legs (`sim/branches/floor.py`, `shard_targets`): CI's `sim-floor` runs one leg per shard, so every target
is judged in exactly one leg, and a planted failure in a target fails the leg that owns it and no other."""
from collections.abc import Iterator
from pathlib import Path

import pytest
import yaml

from gotobeds_app.services import shipped
from gotobeds_app.sim.branches.floor import check_floor, shard_targets, targets
from gotobeds_app.sim.branches.routes import load_routes, missing
from gotobeds_app.sim.sweep.shard import Shard, parse, use

CI = Path(__file__).resolve().parents[4] / ".github" / "workflows" / "ci.yml"
WAT_WAY_DAY = 152
"""Two days after Wat's teaching, the day 150 visit that finishes his way."""


@pytest.fixture(autouse=True)
def whole_again() -> Iterator[None]:
    yield
    use(Shard())


def _legs() -> list[Shard]:
    return [parse(s) for s in yaml.safe_load(CI.read_text())["jobs"]["sim-floor"]["strategy"]["matrix"]["shard"]]


def _owned(leg: Shard) -> frozenset[str]:
    use(leg)
    return shard_targets(shipped().world())


def test_every_target_is_judged_in_exactly_one_of_ci_s_legs_and_each_leg_judges_some():
    owned = [_owned(leg) for leg in _legs()]
    every = targets(shipped().world())
    assert len(owned) > 1 and sorted(t for o in owned for t in o) == sorted(every)
    assert all(owned)


def test_a_planted_unreached_way_fails_the_leg_that_owns_it_and_no_other():
    w = shipped().world()
    unreached = missing(next(r for r in load_routes(w) if r.to == "honest_prices"), "wat_teaches_calling", "ask")
    wat = frozenset({"way:wat"})
    results = {str(leg): check_floor(shipped(), (unreached,), {}, _owned(leg) & wat, day=WAT_WAY_DAY, checked=False)
               for leg in _legs()}
    failing = [leg for leg, checked in results.items() if checked.failures]
    assert len(failing) == 1
    assert [f.violation.detail for f in results[failing[0]].failures] == ["way:wat reached by no route"]
