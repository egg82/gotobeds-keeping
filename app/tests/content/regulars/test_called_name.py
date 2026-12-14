"""A name fill says what the narration calls a villager (`engine.called_name`): their `called` when set, else the first
word of their `name`. Every fill that names a villager reads it, so a villager with a `called` is never named another way."""
from dataclasses import replace
from pathlib import Path

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import returned_fills
from gotobeds_app.api.views.exits import fills
from gotobeds_app.api.views.wall.squeeze import first_name
from gotobeds_app.services import shipped
from tests.marsh_contract.build import on

LIB = shipped()
API = Path(__file__).resolve().parents[3] / "gotobeds_app" / "api"
ROW = {"id": "p", "name": "Pellam Cobb", "role": "regular", "source": "draft"}


def called_as(word: str):
    """The shipped world with the villager of the first visit called `word`, and that visit."""
    visit = LIB.content.visits[0]
    villagers = tuple(replace(v, called=word) if v.id == visit.villager else v for v in LIB.content.villagers)
    return replace(LIB.world(), content=replace(LIB.content, villagers=villagers)), visit


def test_a_villager_is_called_their_called_else_the_first_word_of_their_name() -> None:
    assert engine.villager_from_data(ROW).called is None
    assert engine.villager_from_data({**ROW, "called": "Cobb"}).called == "Cobb"
    with pytest.raises(engine.ContentFormatError):
        engine.villager_from_data({**ROW, "called": 3})
    content = replace(LIB.content, villagers=(engine.villager_from_data(ROW), engine.villager_from_data({**ROW, "id": "q", "called": "Cobb"})))
    assert [engine.called_name(content, x) for x in ("p", "q")] == ["Pellam", "Cobb"]


def test_the_shipped_cobb_is_called_mr_cobb() -> None:
    assert engine.called_name(LIB.content, "cobb") == "Mr Cobb"


def test_every_fill_that_names_a_villager_says_what_they_are_called() -> None:
    world, visit = called_as("Zed")
    state = on(10, ())
    assert fills(state, world, visit)["visitor"] == "Zed"
    assert returned_fills(replace(state, returned=(9, visit.villager)), world) == {"visitor": "Zed"}
    assert first_name(world, visit.id) == "Zed"


def cuts_a_name(text: str) -> bool:
    return ".name.split(" in text


def test_no_api_view_cuts_a_name_into_words_itself() -> None:
    files = sorted(API.rglob("*.py"))
    assert len(files) > 20 and cuts_a_name("who = person(c, v).name.split(' ')[0]"), "the scan would pass on nothing"
    assert [f.name for f in files if cuts_a_name(f.read_text())] == []


def test_the_person_view_carries_called_so_the_page_never_cuts_a_name() -> None:
    from gotobeds_app.api.views.items import person

    cobb = person(LIB.content, "cobb")
    assert (cobb.name, cobb.called) == ("Pellam Cobb", "Mr Cobb")
    assert all(person(LIB.content, v.id).called == engine.called_name(LIB.content, v.id) for v in LIB.content.villagers)
