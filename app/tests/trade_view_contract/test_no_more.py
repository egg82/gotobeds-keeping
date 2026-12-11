"""A counter remedy nothing makes or brings in again says so, on the trade card and the stock; one any way can restock
never does."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.api.counter_views import trade_view
from gotobeds_app.api.stock_views import stock_view
from gotobeds_app.engine import State, Term, World, content_from_data

from tests.make_contract import build as mb
from tests.visits_contract import build as vb


def _recipe(data: dict[str, Any]) -> None:
    data["recipes"].append({"id": "r_tea", "inputs": {"dew": 1}, "hours": 1, "makes": "tea",
                            "known_from": {"day": 1, "slot": "morning"}, **mb.SRC})


def _trade(data: dict[str, Any]) -> None:
    next(v for v in data["visits"] if v["id"] == "t_b")["offers"].append("tea")


def _sourcing(data: dict[str, Any]) -> None:
    data["sourcing"] = [{"id": "cart", "name": "Cart", "from": {"kind": "herb_bed"}, "hours": 1, "brings": {"tea": 1}, **mb.SRC}]


def world(plant: Any = None) -> World:
    data = mb.content_data()
    if plant is not None:
        plant(data)
    return World(vb.calendar(), content_from_data(data), vb.cases())


def paying(w: World, **fields: Any) -> World:
    """`w` with one reply of a diagnosis visit changed by `fields` to pay out `tea`, which the data format does not allow."""
    c = w.content
    visit = next(v for v in c.visits if v.id == "d_owe")
    reply = replace(visit.on_outcome["cured_a"], **fields)
    visits = tuple(replace(v, on_outcome={**v.on_outcome, "cured_a": reply}) if v is visit else v for v in c.visits)
    return World(w.calendar, replace(c, visits=visits), w.cases)


def flags(w: World, state: State) -> dict[str, bool]:
    visit = next(v for v in w.content.visits if v.id == "t_a")
    return {h.id: h.no_more for h in trade_view(state, w, visit).holdings}


def test_remedies_with_no_way_in_say_so_and_made_ones_do_not() -> None:
    w = world()
    state = vb.to_counter(vb.start(w), w, "t_a")
    assert flags(w, state) == {"salt": False, "moss": False, "tonic": False, "tea": True}
    assert {s.id: s.no_more for s in stock_view(state, w.content)} == {"salt": False, "dew": False, "fern": False, "tea": True,
                                                                         "draught": True}


@pytest.mark.parametrize("plant", [_recipe, _trade, _sourcing], ids=["recipe", "trade offer", "sourcing"])
def test_a_remedy_something_restocks_never_says_so(plant: Any) -> None:
    w = world(plant)
    state = vb.to_counter(vb.start(w), w, "t_a")
    assert flags(w, state)["tea"] is False
    assert {s.id: s.no_more for s in stock_view(state, w.content)}["tea"] is False


@pytest.mark.parametrize("fields", [{"pays": (("tea", 1),)},
                                    {"terms": (Term("t", "rarity", "n", "l", brings=(("tea", 1),)),)}], ids=["pays", "rarity"])
def test_a_remedy_a_patron_pays_never_says_so(fields: dict[str, Any]) -> None:
    w = paying(world(), **fields)
    state = vb.to_counter(vb.start(w), w, "t_a")
    assert flags(w, state)["tea"] is False
