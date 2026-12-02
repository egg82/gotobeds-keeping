"""An ending's `fiction` (`engine/content/parse_endings.py`) and a `when` on it (`fiction_state`, `ending_when`): a scene
keyed on what is true in the ending's world, whichever ending carries it."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content.endings.checks import ending_when
from gotobeds_app.engine import (UNREACHED, ContentFormatError, Days, PlayedDay, Scene, Slot, When, endings_from_data,
                                 fiction_state, scene_from_data)
from tests.ending_contract.build import DAY, ENDINGS, on, world


def _carried_by(*ids: str) -> dict[str, Any]:
    return {**ENDINGS, "endings": [{**e, "fiction": ["three_parishes"]} if e["id"] in ids else e
                                   for e in ENDINGS["endings"]]}


@pytest.mark.parametrize("fiction", [["two_parishes"], ["three_parishes", "three_parishes"], []])
def test_an_ending_s_fiction_names_known_facts_once_each(fiction: list[str]):
    data = {**ENDINGS, "endings": [{**ENDINGS["endings"][0], "fiction": fiction}]}
    with pytest.raises(ContentFormatError) as raised:
        endings_from_data(data, "endings")
    assert (raised.value.where, raised.value.reason) == ("endings.endings[0].fiction", "bad_value")


def test_a_when_on_fiction_holds_coloured_once_the_ending_reached_carries_it():
    w = world(_carried_by("b_own"))
    assert endings_from_data(_carried_by("b_own")).endings[1].fiction == ("three_parishes",)
    assert fiction_state(on(trust={"b": 4}, finished={"b": 1}), w, "three_parishes") == "light"
    assert fiction_state(on(trust={"a": 4}, finished={"a": 1}), w, "three_parishes") == UNREACHED
    assert fiction_state(on(day=DAY - 1, trust={"b": 4}, finished={"b": 1}), w, "three_parishes") == UNREACHED
    assert fiction_state(on(trust={"b": 4}, finished={"b": 1}), world(), "three_parishes") == UNREACHED


def test_a_when_on_fiction_parses_beside_another_condition():
    scene = scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft",
                             "when": [{"fiction": "three_parishes", "is": ["light"]}, {"beat": "b", "is": ["seen"]}]})
    assert scene.when is not None
    assert [(c.fiction, c.beat, c.states) for c in scene.when.conditions] == [
        ("three_parishes", None, ("light",)), (None, "b", ("seen",))]


def test_a_when_on_fiction_names_one_some_ending_carries_and_its_colourings():
    days = Days((PlayedDay(DAY, {Slot.MORNING: ("s",), Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft"),), ())
    content = replace(world(_carried_by("b_own", "shop")).content, days=days, scenes=(Scene("s", (), (), "draft"),))

    def problems(when: When, is_visit: bool = False, c: Any = content) -> list[tuple[str, str]]:
        return [(p.where, p.reason) for p in ending_when(c, "w", when, "s", is_visit)]
    assert problems(When(None, ("light", "few"), fiction="three_parishes")) == []
    assert problems(When(None, ("light",), fiction="three_parishes"), c=world().content) == [("w.fiction", "unknown_id")]
    assert problems(When(None, ("lots",), fiction="three_parishes")) == [("w.is[0]", "unknown_state")]
    assert problems(When(None, ("light",), fiction="three_parishes"), True) == [("w.is[0]", "unsettled_state")]
