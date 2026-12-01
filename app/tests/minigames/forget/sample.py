"""Forgetting cases for the tests, ported from the minigame prototype's FORGET block (the design's brewing table, section
5). `first_data()` is its guided First (light the door, cut its tie to her boy; the moss stops the fire); `bundle_data()`
its seven-herb bundle, where keeping the skating costs one memory more."""
import copy
from typing import Any

from gotobeds_app.minigames.forget import Case, case_from_data

RULE = "r"


def herb(ident: str, kind: str, **extra: Any) -> dict[str, Any]:
    out: dict[str, Any] = {"id": ident, "short": ident.title(), "kind": kind, "rule": RULE, **extra}
    if kind != "moss":
        out.setdefault("memory", f"the {ident}")
    return out


def tie(a: str, b: str) -> dict[str, Any]:
    return {"id": f"{a}_{b}", "herbs": [a, b]}


FIRST: dict[str, Any] = {
    "id": "first",
    "herbs": [herb("wed", "moss"), herb("door", "reed"), herb("son", "myrtle", catches_from="door")],
    "ties": [tie("door", "son"), tie("door", "wed")],
    "burn": ["door"],
    "spare": ["son"],
    "outcomes": {"done": "door_forgotten"},
    "guide": {
        "steps": [
            {"act": {"kind": "light", "herb": "door"}, "lights": [{"kind": "herb", "id": "door"}],
             "do": "Light the door.", "why": "She asked to lose the door."},
            {"act": {"kind": "cut", "tie": "door_son"}, "lights": [{"kind": "tie", "id": "door_son"}, {"kind": "herb", "id": "son"}],
             "do": "Cut the tie between the door and her boy.", "why": "Reed passes fire to everything tied to it."},
            {"act": {"kind": "commit"}, "lights": [{"kind": "herb", "id": "wed"}],
             "do": "Light it.", "why": "The wedding is moss and never burns, so only the door will go."},
        ],
        "walk": ["The door burned. The cut tie kept her boy safe, and the fire stopped at the moss."],
    },
}

BUNDLE: dict[str, Any] = {
    "id": "bundle",
    "herbs": [herb("wed", "moss"), herb("door", "reed"), herb("skate", "reed"), herb("knock", "reed"),
              herb("son", "reed"), herb("dyke", "myrtle", catches_from="door", passes_to="coat"),
              herb("coat", "myrtle", catches_from="dyke", passes_to="knock")],
    "ties": [tie("wed", "door"), tie("wed", "knock"), tie("door", "skate"), tie("skate", "knock"), tie("door", "son"),
             tie("door", "dyke"), tie("son", "dyke"), tie("dyke", "coat"), tie("coat", "knock")],
    "burn": ["door", "knock"],
    "spare": ["son"],
    "wish": "skate",
    "outcomes": {"wish_kept": "kept_the_ice", "wish_lost": "lost_the_ice"},
}


def first_data() -> dict[str, Any]:
    return copy.deepcopy(FIRST)


def bundle_data() -> dict[str, Any]:
    return copy.deepcopy(BUNDLE)


def first() -> Case:
    return case_from_data(first_data())


def bundle() -> Case:
    return case_from_data(bundle_data())
