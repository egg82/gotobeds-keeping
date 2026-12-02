"""The named player policies, read from `policies.json` (format in `__init__.py`)."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from gotobeds_app.engine import World

from ..players import PLAYERS

POLICIES_FILE = Path(__file__).with_name("policies.json")
SERVES = ("trust", "real_problems", "workings")
EBBA = ("back_step", "partway")
AIMED = ("trust", "real_problems")
"""What `serves` takes an ending kind to aim at; `"workings"` aims at none."""


@dataclass(frozen=True)
class Policy:
    name: str
    aims_at: str | None = None
    """The ending kind whose rows it aims at, one variant of the policy per row; None for a policy that aims at none."""
    serves: str | None = None
    """How an aimed visit is served: `"trust"` (for the most trust, its patrons' visits), `"real_problems"` (each
    patron's real problem met, by no working) or `"workings"` (every visit by forbidden work that writes no name)."""
    miss: float = 0.0
    """The chance an aimed visit slips and is let go."""
    neglect: float = 0.0
    """The chance a visit it does not aim at is let go."""
    diagnosis_error: float = 0.0
    """The chance an aimed diagnosis is served a plausible wrong outcome from its case's options, in place of the aimed one."""
    harmless: bool = False
    """It never threads, renews, calls back or burns."""
    waits: bool = False
    """It lets days go by waiting, as the diligent player does."""
    light: bool = False
    """Its runs are the ones the endings' `light_reach` is held against."""
    player: str | None = None
    """A seeded player of `players.PLAYERS` that plays it unsteered."""
    ebba: str | None = None
    """Where its runs leave Ebba's figure, held by `story/pace.py`: `"back_step"` or `"partway"` (post 6 to 1)."""


def _chance(data: dict[str, Any], key: str) -> float:
    value = float(data.get(key, 0.0))
    if not 0.0 <= value <= 1.0:
        raise ValueError(f"policy {data['name']}: {key} {value} is not a chance")
    return value


def _policy(data: dict[str, Any]) -> Policy:
    if data.get("serves") is not None and data["serves"] not in SERVES:
        raise ValueError(f"policy {data['name']}: serves {data['serves']} is not one of {SERVES}")
    if (data.get("serves") in AIMED) != (data.get("aims_at") is not None):
        raise ValueError(f"policy {data['name']}: aims_at and serves {' or '.join(AIMED)} come together")
    if data.get("player") is not None and data["player"] not in PLAYERS:
        raise ValueError(f"policy {data['name']}: no player {data['player']}")
    if data.get("ebba") is not None and data["ebba"] not in EBBA:
        raise ValueError(f"policy {data['name']}: ebba {data['ebba']} is not one of {EBBA}")
    return Policy(str(data["name"]), data.get("aims_at"), data.get("serves"), _chance(data, "miss"),
                  _chance(data, "neglect"), _chance(data, "diagnosis_error"), bool(data.get("harmless", False)),
                  bool(data.get("waits", False)), bool(data.get("light", False)), data.get("player"), data.get("ebba"))


def load_policies(path: Path = POLICIES_FILE) -> tuple[Policy, ...]:
    return tuple(_policy(p) for p in json.loads(path.read_text())["policies"])


def variants(world: World, policy: Policy) -> tuple[str | None, ...]:
    """The ending rows `policy` aims at, one run per row; `(None,)` for a policy that aims at none."""
    endings = world.content.endings
    if policy.aims_at is None or endings is None:
        return (None,)
    return tuple(e.id for e in endings.endings if e.kind == policy.aims_at)
