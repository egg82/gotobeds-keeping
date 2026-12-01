"""Sample ring cases for the tests. `base_data()` is the mock-up's six-place Kit's keeping (its charms and its goal);
`small_data()` a three-place case with one winning ring."""
import copy
from typing import Any

from gotobeds_app.minigames.ring import Case, case_from_data

RULE = "r"


def charm(ident: str, kind: str, **extra: Any) -> dict[str, Any]:
    return {"id": ident, "name": ident.title(), "kind": kind, "rule": RULE, **extra}


BASE: dict[str, Any] = {
    "id": "six",
    "places": 6,
    "charms": [
        charm("tooth", "name", names="kit"),
        charm("hand", "name", names="kit", asks=True),
        charm("ring", "hold"),
        charm("grass", "root"),
        charm("feather", "free"),
        charm("lead", "lead"),
    ],
    "subjects": [{"id": "kit", "name": "Kit"}],
    "goal": "kit",
    "holds": {"fast": "kept_fast", "asked": "kept_asked"},
    "cost": {"years": 2, "source": "placeholder"},
}

SMALL: dict[str, Any] = {
    "id": "small",
    "places": 3,
    "charms": [charm("tooth", "name", names="kit"), charm("bit", "hold"), charm("grass", "root"), charm("feather", "free")],
    "subjects": [{"id": "kit", "name": "Kit"}],
    "goal": "kit",
    "holds": {"fast": "kept"},
    "cost": {"years": 1, "source": "placeholder"},
    "guide": {
        "steps": [
            {"act": {"kind": "place", "charm": "tooth", "at": 0}, "lights": [{"kind": "subject", "id": "kit"}], "do": "d", "why": "w"},
            {"act": {"kind": "place", "charm": "bit", "at": 1}, "lights": [{"kind": "charm", "id": "bit"}], "do": "d", "why": "w"},
            {"act": {"kind": "place", "charm": "grass", "at": 2}, "lights": [], "do": "d", "why": "w"},
            {"act": {"kind": "commit"}, "lights": [], "do": "d", "why": "w"},
        ],
        "walk": ["w"],
    },
}


def base_data() -> dict[str, Any]:
    return copy.deepcopy(BASE)


def small_data() -> dict[str, Any]:
    return copy.deepcopy(SMALL)


def base() -> Case:
    return case_from_data(base_data())


def small() -> Case:
    return case_from_data(small_data())
