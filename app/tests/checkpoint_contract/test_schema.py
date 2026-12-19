"""The state's stored form is the one its FORMAT recorded: a change to the form fails here until FORMAT goes up, the new
form's hash is recorded and UPGRADES carries the old format forward (`engine/stored/upgrades.py`)."""
from dataclasses import dataclass
from enum import Enum

from gotobeds_app import engine
from gotobeds_app.engine.stored import upgrades
from tests.checkpoint_contract.schema import schema_hash

SCHEMAS = {1: "f0b0b05f54585e34", 2: "59b2342934a24061", 3: "30687c329a1c44fc", 4: "30687c329a1c44fc",
           5: "d7c7224d88ac254c", 6: "ca767530097e6514", 7: "ca767530097e6514", 8: "60f053534ad92117",
           9: "5dca80175b845cf7", 10: "93f7497017aafc6d", 11: "84aa6c2ccc2c9f06", 12: "84aa6c2ccc2c9f06",
           13: "84aa6c2ccc2c9f06",
           14: "83ecfe6dde6ef027"}
"""Each format's stored form, by `schema_hash(State)` when it was the build's FORMAT. Written once per format."""
MOVED = ("the state's stored form moved: raise FORMAT in engine/stored/upgrades.py, add UPGRADES[old] carrying the old "
         "form forward, record the new hash here, and write the new format's goldens "
         "(python -m tests.checkpoint_contract.write golden)")


def test_the_states_stored_form_is_the_one_its_format_recorded():
    assert schema_hash(engine.State) == SCHEMAS.get(engine.FORMAT), MOVED


def test_every_readable_format_has_its_form_recorded():
    assert sorted(SCHEMAS) == list(range(upgrades.OLDEST_FORMAT, engine.FORMAT + 1))


class Colour(Enum):
    RED = "red"
    BLUE = "blue"


class Recoloured(Enum):
    RED = "red"
    BLUE = "navy"


@dataclass(frozen=True)
class Inner:
    ids: tuple[str, ...]
    colour: Colour


@dataclass(frozen=True)
class Planted:
    day: int
    inner: Inner
    name: str | None = None


@dataclass(frozen=True)
class Reordered:
    name: str | None
    inner: Inner
    day: int


@dataclass(frozen=True)
class Added:
    day: int
    inner: Inner
    name: str | None = None
    extra: bool = False


@dataclass(frozen=True)
class Retyped:
    day: str
    inner: Inner
    name: str | None = None


@dataclass(frozen=True)
class InnerRecoloured:
    ids: tuple[str, ...]
    colour: Recoloured


@dataclass(frozen=True)
class Deeper:
    day: int
    inner: InnerRecoloured
    name: str | None = None


def test_planted_changes_to_a_stored_form_each_move_its_hash_and_a_reorder_does_not():
    base = schema_hash(Planted)
    assert schema_hash(Reordered) == base
    moved = [schema_hash(t) for t in (Added, Retyped, Deeper)]
    assert base not in moved and len(set(moved)) == 3
