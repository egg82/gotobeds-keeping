"""Golden checkpoints: states the simulator played, stored once per format under `golden/<format>/`, load through the
upgrade chain and render under this build's rules and content, as a player's checkpoint at that format would. The goldens
of this build's FORMAT are its stored form exactly."""
import json
from pathlib import Path

import pytest

from gotobeds_app import engine
from gotobeds_app.api.play_views import state_view
from gotobeds_app.api.save_views import summary_of
from gotobeds_app.engine.state import Wire
from gotobeds_app.engine.stored import upgrades
from gotobeds_app.engine.stored.upgrades import Step
from gotobeds_app.services import shipped
from tests.checkpoint_contract.write import GOLDEN


def goldens() -> list[tuple[int, Path]]:
    return sorted((int(d.name), f) for d in GOLDEN.iterdir() if d.is_dir() for f in sorted(d.glob("*.json")))


def read(path: Path) -> Wire:
    found: Wire = json.loads(path.read_text())
    return found


def rendered(fmt: int, data: Wire) -> engine.State:
    state = engine.state_from_stored(fmt, data)
    world = shipped().world()
    summary_of(state, world)
    state_view(1, state, world, later_save=True)
    return state


def test_every_readable_format_has_goldens():
    held = {fmt for fmt, _ in goldens()}
    assert held == set(range(upgrades.OLDEST_FORMAT, engine.FORMAT + 1)), (
        "write this format's goldens: python -m tests.checkpoint_contract.write golden")


@pytest.mark.parametrize("fmt,path", goldens(), ids=lambda v: v.name if isinstance(v, Path) else str(v))
def test_a_golden_checkpoint_loads_upgrades_and_renders(fmt: int, path: Path):
    state = rendered(fmt, read(path))
    if fmt == engine.FORMAT:
        assert engine.state_to_wire(state) == read(path)


def test_a_planted_golden_of_the_wrong_shape_does_not_load():
    fmt, path = goldens()[-1]
    data = read(path)
    rendered(fmt, data)
    with pytest.raises(ValueError):
        rendered(fmt, {k: v for k, v in data.items() if k != "hours_left"})


def test_a_planted_format_with_no_step_strands_its_goldens(monkeypatch: pytest.MonkeyPatch):
    """The newest format's golden, so the identity steps planted below carry a state the current form already holds."""
    fmt, path = goldens()[-1]
    monkeypatch.setattr(upgrades, "FORMAT", engine.FORMAT + 1)
    monkeypatch.setattr(upgrades, "UPGRADES", {})
    with pytest.raises(ValueError, match=r"no step for FORMAT \d+->\d+"):
        upgrades.state_from_stored(fmt, read(path))
    monkeypatch.setattr(upgrades, "UPGRADES", {f: Step(dict) for f in range(upgrades.OLDEST_FORMAT, engine.FORMAT + 1)})
    upgrades.state_from_stored(fmt, read(path))
