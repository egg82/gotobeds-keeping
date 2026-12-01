"""Worlds for the sourcing contract tests, built from the documented content format on the visits contract's calendar:
day 1 is Monday 2 February 2026, the `tue` event holds on days 2 and 9, `dusk` closes day 4's afternoon.

Ingredients: root (herb bed), salt (the `tue` event), fern (herb bed). Counter remedies: bottle (1 on day one), tea (0).
Sourcing, in this order: `bed` (herb bed, 2 hours, brings root 1 and fern 2, wants nothing), `cart` (the `tue` event,
1 hour, brings salt 2, wants one of bottle then tea), `big` (herb bed, 9 hours, brings root 1).
Visits: `d_owe` (case_a, due in 6 days; served c1 with r1 it owes a tea, which the shop does not hold), in day 1's
morning; day 8 is played and empty. `owe(w)` is day 1's morning with `d_owe` served, so work stays open."""
from typing import Any

from gotobeds_app.engine import Command, Refused, Serve, State, World, apply, content_from_data

from tests.visits_contract import build as vb

SRC = {"source": "draft"}
SOURCING: list[dict[str, Any]] = [
    {"id": "bed", "name": "Tend the bed", "from": {"kind": "herb_bed"}, "hours": 2, "brings": {"root": 1, "fern": 2}, **SRC},
    {"id": "cart", "name": "Order from the cart", "from": {"kind": "event", "event": "tue"}, "hours": 1,
     "brings": {"salt": 2}, "wants": ["bottle", "tea"], **SRC},
    {"id": "big", "name": "Dig all day", "from": {"kind": "herb_bed"}, "hours": 9, "brings": {"root": 1}, **SRC},
]
PLAYED = ((1, vb.day_of(["d_owe"])), (8, vb.day_of()))
D_OWE: dict[str, Any] = {"id": "d_owe", "villager": "wilf", "kind": "diagnosis", "case": "case_a", "request": ["l_req"],
                         "due_in_days": 6, "on_outcome": {"cured_a": {"meets": "real_problem", "line": "l_out", "hands_over": "tea"}},
                         **SRC}


def content_data(on_hand: dict[str, int] | None = None, sourcing: list[dict[str, Any]] | None = None,
                 played: tuple[tuple[int, dict[str, list[str]]], ...] = PLAYED) -> dict[str, Any]:
    held = {"bottle": 1, "tea": 0, **(on_hand or {})}
    data = vb.content_data(played)
    data["ingredients"] = [
        {"id": "root", "name": "Root", "from": [{"kind": "herb_bed"}], **SRC},
        {"id": "salt", "name": "Salt", "from": [{"kind": "event", "event": "tue"}], **SRC},
        {"id": "fern", "name": "Fern", "from": [{"kind": "herb_bed"}], **SRC},
    ]
    data["remedies"] = [{"id": r, "name": r.title(), "on_hand": held[r], **SRC} for r in ("bottle", "tea")]
    data["visits"] = [D_OWE]
    data["sourcing"] = SOURCING if sourcing is None else sourcing
    return data


def world(on_hand: dict[str, int] | None = None, sourcing: list[dict[str, Any]] | None = None,
          played: tuple[tuple[int, dict[str, list[str]]], ...] = PLAYED) -> World:
    return World(vb.calendar(), content_from_data(content_data(on_hand, sourcing, played)), vb.cases())


def owe(w: World) -> State:
    """Day 1's morning with `d_owe` diagnosed and owed its tea."""
    return apply(vb.start(w), Serve("d_owe", "c1", "r1"), w)


def refuses(state: State, command: Command, w: World, code: str) -> None:
    try:
        apply(state, command, w)
    except Refused as refused:
        assert refused.reason == code, f"{command}: refused {refused.reason}, wanted {code}"
    else:
        raise AssertionError(f"{command} was not refused (wanted {code})")
