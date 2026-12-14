"""A smoke spends one of each herb-bed plant bound into it (#991; `HearthSmoke`, `counter/daylight.py`): the whole bundle,
whatever the plan burns, and only the herbs whose `ingredient` names one. Short of one, `Daylight` is refused
`not_in_stock` and nothing is spent."""
from typing import Any

from gotobeds_app.content.forgettings import HearthSmoke
from gotobeds_app.engine import Daylight, World, apply, content_from_data
from gotobeds_app.minigames import forget
from tests.back_room_contract.build import Case
from tests.minigames.bottle.test_counter_bottle import bottle_content, here
from tests.minigames.forget.test_smoke import smoke_data
from tests.visits_contract.build import calendar, refusal

BOUND = ("sage", "rue", "")


def _bound() -> forget.Case:
    data = smoke_data()
    for h in data["herbs"]:
        if h["id"] in ("sage", "rue"):
            h["ingredient"] = h["id"]
    return forget.case_from_data(data)


def _world(on_hand: dict[str, int]) -> World:
    data: dict[str, Any] = bottle_content()
    reply = data["visits"][0]["on_outcome"].pop("band_called")
    data["visits"][0]["on_outcome"]["bound"] = {**reply, "daylight": {"kind": "smoke", "case": "s1", "miss": "m"}}
    data["visits"][0]["picks"][0]["outcome"] = "bound"
    data["ingredients"] = [{"id": x, "name": x.title(), "on_hand": n, "from": [{"kind": "herb_bed"}], "source": "draft"}
                           for x, n in on_hand.items()]
    return World(calendar(), content_from_data(data), {"case": Case()}, smokes={"s1": HearthSmoke(_bound())})


def test_binding_a_smoke_spends_one_of_each_bed_plant_in_the_bundle() -> None:
    w = _world({"sage": 2, "rue": 1, "mint": 3})
    after = apply(here(w), Daylight("v_wil", BOUND), w)
    assert dict(after.stock) == {"sage": 1, "mint": 3}, "rue spent though the plan spares it; mint names no ingredient"


def test_a_smoke_short_of_a_bed_plant_is_refused_and_spends_nothing() -> None:
    w = _world({"sage": 1, "rue": 0})
    before = here(w)
    assert refusal(before, Daylight("v_wil", BOUND), w) == "not_in_stock"
    assert dict(before.stock) == {"sage": 1}


def test_a_smoke_whose_asker_brings_the_herbs_spends_none_and_is_not_refused_short() -> None:
    w = _world({"sage": 0, "rue": 0})
    data = smoke_data()
    for h in data["herbs"]:
        if h["id"] in ("sage", "rue"):
            h["ingredient"] = h["id"]
    brought = World(w.calendar, w.content, w.cases, smokes={"s1": HearthSmoke(forget.case_from_data({**data, "herbs_from": "asker"}))})
    after = apply(here(brought), Daylight("v_wil", BOUND), brought)
    assert after.results[-1] == ("v_wil", "bound") and dict(after.stock) == {}


def test_a_smoke_with_no_bed_plants_spends_nothing() -> None:
    w = _world({"sage": 1})
    free = World(w.calendar, w.content, w.cases, smokes={"s1": HearthSmoke(forget.case_from_data(smoke_data()))})
    after = apply(here(free), Daylight("v_wil", BOUND), free)
    assert dict(after.stock) == {"sage": 1}
    assert after.results[-1] == ("v_wil", "bound")
