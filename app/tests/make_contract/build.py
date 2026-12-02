"""Worlds for the make contract tests, hand-built from the documented content format. Day 1 is Monday 2 February 2026;
the visits calendar of `visits_contract.build` closes day 3's morning and day 4's afternoon.

Stock on day one: salt 3, dew 5, fern 2 (kept), moss 0; tea 1, tonic 0, balm 0, draught 2 (override with `on_hand`).
Recipes: r_tonic (salt 2 + dew 1, 2 hours, makes tonic, known day 1 morning), r_late (dew 1, makes balm, known from day 2
afternoon), r_kept (fern 1 + dew 1, kept input: nothing made), r_bighours (moss 1, 99 hours), r_salt9 (salt 9), r_mastery (dew 1, hours 3 then 2 then 1 by times made)."""
from typing import Any

from gotobeds_app.engine import Command, Refused, State, World, apply, content_from_data

from tests.visits_contract import build as vb

SRC = {"source": "draft"}


def _line(ident: str) -> dict[str, Any]:
    return {"id": ident, "speaker": "shop", "mood": "neutral", "text": ident, **SRC}


def _recipe(ident: str, inputs: dict[str, int], hours: int | list[int], makes: str, day: int = 1, slot: str = "morning",
            unchanged: str | None = None) -> dict[str, Any]:
    recipe: dict[str, Any] = {"id": ident, "inputs": inputs, "hours": hours, "makes": makes,
                              "known_from": {"day": day, "slot": slot}, **SRC}
    if unchanged:
        recipe["unchanged"] = unchanged
    return recipe


def _outcomes(**hands: str | None) -> dict[str, Any]:
    """on_outcome for case_a: each keyword is an outcome id mapped to the counter remedy it hands over (None: none)."""
    out: dict[str, Any] = {}
    for outcome, remedy in hands.items():
        entry: dict[str, Any] = {"meets": "real_problem", "line": "l_out"}
        if remedy:
            entry["hands_over"] = remedy
            entry["promised"] = ["l_prom"]
        out[outcome] = entry
    return out


def _diagnosis(ident: str, days: int | None, **hands: str | None) -> dict[str, Any]:
    visit: dict[str, Any] = {"id": ident, "villager": "wilf", "kind": "diagnosis", "case": "case_a",
                             "request": ["l_req"], "on_outcome": _outcomes(**hands), **SRC}
    if days is not None:
        visit["due_in_days"] = days
    return visit


def _trade(ident: str, offers: list[str], wants: list[str]) -> dict[str, Any]:
    return {"id": ident, "villager": "wilf", "kind": "trade", "opening": ["l_req"], "offers": offers, "wants": wants, **SRC}


def content_data(on_hand: dict[str, int] | None = None) -> dict[str, Any]:
    held = {"salt": 3, "dew": 5, "fern": 2, "moss": 0, "tea": 1, "tonic": 0, "balm": 0, "draught": 2, **(on_hand or {})}

    def item(ident: str, **extra: Any) -> dict[str, Any]:
        return {"id": ident, "name": ident.title(), "on_hand": held[ident], **extra, **SRC}

    return {
        "villagers": [{"id": "wilf", "name": "Wilf", "role": "patron", **SRC}],
        "ingredients": [item(i, **{"from": [{"kind": "herb_bed"}]}) for i in ("salt", "dew", "moss")]
        + [item("fern", **{"from": [{"kind": "herb_bed"}], "kept": True})],
        "remedies": [item(i) for i in ("tea", "tonic", "balm", "draught")],
        "recipes": [
            _recipe("r_tonic", {"salt": 2, "dew": 1}, 2, "tonic"),
            _recipe("r_late", {"dew": 1}, 1, "balm", day=2, slot="afternoon"),
            _recipe("r_kept", {"fern": 1, "dew": 1}, 1, "balm", unchanged="l_unch"),
            _recipe("r_bighours", {"moss": 1}, 99, "balm"),
            _recipe("r_salt9", {"salt": 9}, 1, "balm"),
            _recipe("r_mastery", {"dew": 1}, [3, 2, 1], "balm"),
        ],
        "lines": [_line(x) for x in ("l_req", "l_out", "l_prom", "l_unch")],
        "visits": [
            _trade("t_a", ["salt", "moss"], ["tonic", "tea"]),
            _trade("t_b", ["moss"], ["tonic"]),
            _diagnosis("d_plain", 3, cured_a=None),
            _diagnosis("d_owe", 3, cured_a="draught", worse_a=None),
            _diagnosis("d_owe_b", 2, cured_a="tonic"),
            _diagnosis("d_nodue", None, cured_a=None),
            _diagnosis("d_undiag", 3, cured_a=None, slept_a="draught"),
        ],
        "scenes": [],
        "days": {"played": [
            {"day": 1, "morning": ["d_owe", "d_owe_b", "d_plain", "t_a", "t_b", "d_nodue"], "afternoon": ["d_undiag"],
             "night": [], **SRC},
            {"day": 3, "morning": ["t_a"], "afternoon": [], "night": [], **SRC},
        ], "unplaced": []},
    }


def world(on_hand: dict[str, int] | None = None) -> World:
    return World(vb.calendar(), content_from_data(content_data(on_hand)), vb.cases())


def ids(state: State) -> list[str]:
    """The visits on the ledger, in order."""
    return [o.visit for o in state.ledger]


def refuses(state: State, command: Command, w: World, code: str) -> None:
    """`apply` refuses with `code` (the state, an immutable value, is untouched by definition: compare it anyway)."""
    before = (state.stock, state.ledger, state.results, state.turn, state.hours_left, state.day, state.slot)
    try:
        apply(state, command, w)
    except Refused as refused:
        assert refused.reason == code
    else:
        raise AssertionError(f"{command} was not refused (wanted {code})")
    assert before == (state.stock, state.ledger, state.results, state.turn, state.hours_left, state.day, state.slot)
