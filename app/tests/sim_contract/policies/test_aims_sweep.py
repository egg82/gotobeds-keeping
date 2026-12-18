"""`--aims` plays each aimed row and no other, with no invariant checked and no acceptance forked, and judges the floors alone:
a row below its floor is red over the floor's seeds, and over any other count the readout says it was not checked."""
import json
import random
from collections import Counter
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import Command, EndSlot, State, World
from gotobeds_app.sim import main as sim_main
from gotobeds_app.sim.main import main
from gotobeds_app.sim.policies import Measured, load_policies, measure, variants
from gotobeds_app.sim.policies import runs as policy_runs
from gotobeds_app.sim.policies.reach_floor import load_reach_floor
from gotobeds_app.sim.run import Run, play
from gotobeds_app.sim.story.reach import Reach
from gotobeds_app.sim.sweep.shard import Shard, use
from gotobeds_app.services import shipped
from tests.guided import unheld

SEEDS, FLOORS = load_reach_floor()


def test_an_unchecked_measure_asks_for_no_check_and_no_fork(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[tuple[object, object]] = []

    def idle(state: State, library: Library, world: World, rng: random.Random) -> Command:
        return unheld(state, world, EndSlot())

    def fake(lib: object, seed: int, name: str, day: int, **given: Any) -> Run:
        asked.append((given["checked"], given["forks"]))
        return play(shipped(), seed, name, 3, using=idle)

    monkeypatch.setattr(policy_runs, "play", fake)
    for checked in (True, False):
        measure(shipped(), 1, frozenset({"careful"}), checked=checked)
    assert asked == [(True, True), (False, False)]


def _sweep(monkeypatch: pytest.MonkeyPatch, short: int) -> None:
    """Every aimed row at its floor exactly, with the careful player `short` runs under it."""
    def found(lib: Library, seeds: int, *, only: frozenset[str], jobs: int, checked: bool) -> list[Measured]:
        assert not checked
        rows = [(p, aim) for p in load_policies() if p.name in only for aim in variants(lib.world(), p)]
        assert {f"{p.name}:{aim}" for p, aim in rows} == FLOORS.keys()
        return [Measured(p, aim, Reach(runs=SEEDS, endings=Counter({str(aim): round(FLOORS[f"{p.name}:{aim}"] * SEEDS / 100)
                                                                   - (short if p.name == "careful" else 0)})), ())
                for p, aim in rows]
    monkeypatch.setattr(sim_main, "measure", found)


@pytest.mark.parametrize(("seeds", "short", "red", "checked"), [(SEEDS, 0, 0, "true"), (SEEDS, 1, 1, "true"), (SEEDS - 1, 1, 0, "false")])
def test_one_run_under_a_shipped_floor_is_red_and_other_seeds_say_they_were_not_checked(
        monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], seeds: int, short: int, red: int, checked: str) -> None:
    _sweep(monkeypatch, short)
    assert main(["--aims", "--seeds", str(seeds)]) == red
    out = capsys.readouterr().out
    assert f"event=sim.reach_floor seeds={seeds} floor_seeds={SEEDS} checked={checked} violations={red}" in out
    assert out.count("event=sim.reach_row ") == len(FLOORS) and f"event=sim.reach_holds seeds={seeds} hold_seeds=100 checked=false" in out


def test_a_leg_writes_its_counts_and_leaves_the_floor_to_the_check(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    _sweep(monkeypatch, 1)
    path = tmp_path / "summary.json"
    assert main(["--aims", "--seeds", str(SEEDS), "--shard", "2/4", "--summary", str(path)]) == 0
    use(Shard())
    leg = json.loads(path.read_text())
    assert (leg["shard"], leg["seeds"], leg["said"], leg["shown"]) == ("2/4", SEEDS, [], {}) and leg["rows"].keys() == FLOORS.keys()
