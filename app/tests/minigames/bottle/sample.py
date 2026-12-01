"""Witch bottle cases for the tests, ported from the minigame mock-up's bottle. `first_data()` is a two-layer guided
First (a call, then honey on top, the salt left out); `lettice_data()` the mock-up's Lettice's bottle with the sundew ruling on #99 added:
Jory and the drowned stand in the fen, so the call reaches them only with sundew beneath it, which its
one-step teach shows."""
import copy
from typing import Any

from gotobeds_app.minigames.bottle import Case, case_from_data

RULE = "r"


def item(ident: str, kind: str, **extra: Any) -> dict[str, Any]:
    return {"id": ident, "name": ident.title(), "kind": kind, "rule": RULE, **extra}


def subject(ident: str, living: bool = False, fen: bool = False) -> dict[str, Any]:
    return {"id": ident, "name": ident, "living": living, "fen": fen}


FIRST: dict[str, Any] = {
    "id": "first",
    "items": [item("water", "call", calls=["band"]), item("honey", "gentle"), item("salt", "block")],
    "subjects": [subject("band")],
    "goal": {"comes": ["band"], "gentle": True},
    "layers": 2,
    "outcome": "band_called",
    "guide": {
        "steps": [
            {"act": {"kind": "add", "item": "water"}, "lights": [{"kind": "item", "id": "water"}, {"kind": "subject", "id": "band"}],
             "do": "Put the water in.", "why": "It calls the band. The call goes in first, at the bottom."},
            {"act": {"kind": "add", "item": "honey"}, "lights": [{"kind": "item", "id": "honey"}],
             "do": "Put the honey in.", "why": "Honey makes the call beneath it gentle, so it goes on top."},
            {"act": {"kind": "seal"}, "lights": [{"kind": "subject", "id": "band"}],
             "do": "Seal it.", "why": "Each layer acts on the one beneath it."},
        ],
        "walk": ["The honey sat on the water's call, so the band came up gentle."],
    },
}

LETTICE: dict[str, Any] = {
    "id": "lettice",
    "items": [item("water", "call", calls=["drowned"]), item("braid", "narrow", calls=["jory", "lettice"]),
              item("mirror", "turn_back"), item("honey", "gentle"), item("salt", "block"),
              item("sundew", "reach", ingredient="sundew")],
    "subjects": [subject("drowned", fen=True), subject("jory", fen=True), subject("lettice", living=True)],
    "goal": {"comes": ["jory"], "gentle": True},
    "layers": 5,
    "outcome": "jory_comes",
    "guide": {
        "steps": [
            {"act": {"kind": "add", "item": "sundew"}, "lights": [{"kind": "item", "id": "sundew"}, {"kind": "subject", "id": "jory"}],
             "do": "Put the sundew in first.", "why": "The taken in the fen answer only with sundew beneath."},
        ],
        "walk": ["The sundew lay under the call, so the call reached into the fen."],
    },
}


def first_data() -> dict[str, Any]:
    return copy.deepcopy(FIRST)


def lettice_data() -> dict[str, Any]:
    return copy.deepcopy(LETTICE)


def first() -> Case:
    return case_from_data(first_data())


def lettice() -> Case:
    return case_from_data(lettice_data())
