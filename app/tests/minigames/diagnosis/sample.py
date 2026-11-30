"""Hand-built diagnosis cases for the tests: small, and nothing to do with the story's cases.

`base_data()` is a four-feature table whose truth (a yes, b no, c yes, d no) leaves only condition X standing; Y is
ruled out by `b` alone, Z by `a` alone, W by any of them, so two marks (a and b) are needed. X is treated by r1
(outcome `o1`) and r2 (`o2`); r3 (`o3`) treats the three decoys."""
from typing import Any

from gotobeds_app.minigames.diagnosis import Case, case_from_data


def has(a: str, b: str, c: str, d: str) -> dict[str, str]:
    return {"a": a, "b": b, "c": c, "d": d}


def base_data() -> dict[str, Any]:
    return {
        "id": "base",
        "features": [{"id": f, "name": f"Feature {f}"} for f in "abcd"],
        "conditions": [
            {"id": "X", "name": "Ex", "ends": "r1 or r2.", "has": has("yes", "no", "either", "either")},
            {"id": "Y", "name": "Why", "ends": "r3.", "has": has("yes", "yes", "yes", "no")},
            {"id": "Z", "name": "Zed", "ends": "r3.", "has": has("no", "no", "yes", "no")},
            {"id": "W", "name": "Dub", "ends": "r3.", "has": has("no", "yes", "no", "yes")},
        ],
        "remedies": [
            {"id": "r1", "name": "First", "outcome": "o1"},
            {"id": "r2", "name": "Second", "outcome": "o2"},
            {"id": "r3", "name": "Third", "outcome": "o3"},
        ],
        "treats": {"X": ["r1", "r2"], "Y": ["r3"], "Z": ["r3"], "W": ["r3"]},
        "truth": {"a": "yes", "b": "no", "c": "yes", "d": "no"},
    }


def base() -> Case:
    return case_from_data(base_data())
