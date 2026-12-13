"""Ebba's note that names a remedy nothing makes again is drawn under its `no_more` line, on the trade card and the stock,
keyed on the page's `remedy` field; a remedy that can be restocked draws none."""
from typing import Any

from gotobeds_app.api.counter_views import trade_view
from gotobeds_app.api.stock_views import stock_view
from gotobeds_app.engine import World, content_from_data

from tests.make_contract import build as mb
from tests.visits_contract import build as vb

NOTE = "Wilf wants it, so leave some for him."


def world(remedy: str | None, plant: Any = None) -> World:
    data = mb.content_data()
    if plant is not None:
        plant(data)
    page: dict[str, Any] = {"villager": "wilf", "trades": "Salt for tea.", "ebba": [NOTE], "source": "draft"}
    if remedy is not None:
        page["remedy"] = remedy
    data["book"] = {"pages": [page]}
    return World(vb.calendar(), content_from_data(data), vb.cases())


def _trade(data: dict[str, Any]) -> None:
    next(v for v in data["visits"] if v["id"] == "t_b")["offers"].append("tea")


def notes(w: World) -> tuple[dict[str, list[str]], dict[str, list[str]]]:
    state = vb.to_counter(vb.start(w), w, "t_a")
    visit = next(v for v in w.content.visits if v.id == "t_a")
    return ({h.id: h.ebba_notes for h in trade_view(state, w, visit).holdings},
            {s.id: s.ebba_notes for s in stock_view(state, w.content)})


def test_the_note_naming_a_remedy_with_no_way_back_rides_under_it_on_the_card_and_the_shelf() -> None:
    card, shelf = notes(world("tea"))
    assert card == {"salt": [], "moss": [], "tonic": [], "tea": [NOTE]}
    assert shelf["tea"] == [NOTE] and shelf["draught"] == [] and shelf["salt"] == []


def test_a_note_without_the_field_is_not_drawn() -> None:
    card, shelf = notes(world(None))
    assert card["tea"] == [] and shelf["tea"] == []


def test_a_remedy_something_restocks_draws_no_note_though_a_page_names_it() -> None:
    card, shelf = notes(world("tea", _trade))
    assert card["tea"] == [] and shelf["tea"] == []
