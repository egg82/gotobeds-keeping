"""The stored form's FORMAT and its upgrade chain: a checkpoint written at an older FORMAT is carried forward one step at
a time, on its JSON, before `state_from_wire` reads it (docs/decisions.md, "The game is deterministic; chance decides
flavour only").

When a change moves the state's stored form (a field added, removed, renamed or retyped on `State` or anything it
holds), FORMAT goes up by one and UPGRADES gains the step from the old number. A change that removes a content id a
state can hold (`tests/checkpoint_contract/held.py`) does the same, and its step names the ids it retires in
`removes`. A step is pure and small: it takes the state at its format and gives the state at the next, and raises
ValueError for data that is not at its format. The checkpoint gates (`tests/checkpoint_contract/`) fail on a moved
form with no step, a gap in the chain, a golden checkpoint that no longer loads, or a removed id no step names."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field

from ..state import State, Wire, state_from_wire

FORMAT = 1
"""The stored form this build writes. 1 is the form `state_to_wire` gave when checkpoints began."""
OLDEST_FORMAT = 1
"""The oldest format a checkpoint can hold: every format from here below FORMAT has a step."""


@dataclass(frozen=True)
class Step:
    run: Callable[[Wire], Wire]
    """The state at the step's format, as stored, to the state at the next."""
    removes: Mapping[str, frozenset[str]] = field(default_factory=dict[str, frozenset[str]])
    """The content ids this step retires, by the kind `tests/checkpoint_contract/held.py` names them under: ids a state
    could hold that the content no longer has, each handled by `run`."""


UPGRADES: dict[int, Step] = {}
"""UPGRADES[f] carries a state stored at format f to format f + 1."""


def missing_upgrades() -> list[int]:
    """Formats from OLDEST_FORMAT below FORMAT with no step: each one strands the checkpoints stored at it."""
    return [f for f in range(OLDEST_FORMAT, FORMAT) if f not in UPGRADES]


def upgrade(fmt: int, data: Wire) -> Wire:
    """The state stored at `fmt`, carried to FORMAT; ValueError for a format outside OLDEST_FORMAT to FORMAT, a missing
    step, or data a step refuses. What the last step gives is `state_from_wire`'s to judge."""
    if not OLDEST_FORMAT <= fmt <= FORMAT:
        raise ValueError(f"format {fmt!r} cannot be read (readable: {OLDEST_FORMAT} to {FORMAT})")
    for at in range(fmt, FORMAT):
        if at not in UPGRADES:
            raise ValueError(f"no upgrade from format {at}")
        data = UPGRADES[at].run(data)
    return data


def state_from_stored(fmt: int, data: Wire) -> State:
    """The state a checkpoint stored at `fmt` holds, under this build's form; ValueError when it cannot be read."""
    return state_from_wire(upgrade(fmt, data))


def retired() -> dict[str, set[str]]:
    """Every content id some step retires, by kind."""
    found: dict[str, set[str]] = {}
    for step in UPGRADES.values():
        for kind, ids in step.removes.items():
            found.setdefault(kind, set()).update(ids)
    return found
