"""The endings content (`engine/content/parse_endings.py`, `content/endings/checks.py`) and a `when` on an ending."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content.endings.checks import check_endings, ending_when
from gotobeds_app.engine import ContentFormatError, Days, PlayedDay, Scene, Slot, When, endings_from_data, scene_from_data
from gotobeds_app.engine import Calendar, calendar_from_data
from tests.ending_contract.build import DAY, ENDINGS, calendar_data, world

CONTENT = world().content
CALENDAR = world().calendar


def _keyed(ending: str) -> Calendar:
    data = calendar_data()
    data["events"] = [{"id": "vigil", "name": "Vigil", "closes": ["night"], "closes_in_ending": ending,
                       "when": {"weekdays": ["monday"]}}]
    return calendar_from_data(data)


def _with(*endings: dict[str, Any], day: int = DAY) -> dict[str, Any]:
    return {**ENDINGS, "day": day, "endings": [*ENDINGS["endings"], *endings]}


def placed_on(*days: int) -> Days:
    return Days(tuple(PlayedDay(d, {Slot.MORNING: ("s",), Slot.AFTERNOON: (), Slot.NIGHT: ()}, False, "draft") for d in days), ())


@pytest.mark.parametrize(("kind", "patrons"), [("patron", []), ("patron", ["a", "b"]), ("mix", ["a"]), ("mix", ["a", "a"]),
                                               ("shop", ["a"])])
def test_a_kind_with_the_wrong_patrons_is_refused(kind: str, patrons: list[str]):
    with pytest.raises(ContentFormatError) as raised:
        endings_from_data(_with({"id": "x", "kind": kind, "patrons": patrons, "figures": [], "source": "draft"}), "endings")
    assert (raised.value.where, raised.value.reason) == ("endings.endings[9].patrons", "bad_value")


@pytest.mark.parametrize(("kind", "patrons", "field", "named"), [
    ("patron", ["a"], "finished", ["a"]), ("mix", ["a", "b"], "finished", ["c"]), ("mix", ["a", "b"], "unfinished", []),
    ("shop", [], "unfinished", ["a"])])
def test_a_way_a_mix_requires_names_one_of_its_patrons(kind: str, patrons: list[str], field: str, named: list[str]):
    with pytest.raises(ContentFormatError) as raised:
        endings_from_data(_with({"id": "x", "kind": kind, "patrons": patrons, field: named, "figures": [], "source": "draft"}), "endings")
    assert (raised.value.where, raised.value.reason) == (f"endings.endings[9].{field}", "bad_value")


def test_endings_name_patrons_once_each_on_a_played_day():
    good = replace(CONTENT, days=placed_on(DAY))
    assert check_endings(good, CALENDAR) == () and check_endings(good, _keyed("shop")) == ()
    assert [(p.where, p.reason) for p in check_endings(good, _keyed("vigil_end"))] == [
        ("calendar.events.vigil.closes_in_ending", "unknown_id")]
    bad = replace(good, days=placed_on(DAY + 1), endings=endings_from_data(_with(
        {"id": "x", "kind": "patron", "patrons": ["r"], "card": "card", "figures": [], "source": "draft"},
        {"id": "y", "kind": "mix", "patrons": ["b", "a"], "card": "card", "figures": [], "source": "draft"},
        {"id": "z", "kind": "shop", "patrons": [], "card": "card", "figures": [], "source": "draft"},
        {"id": "w", "kind": "patron", "patrons": ["q"], "card": "card", "figures": [], "source": "draft"})))
    assert [(p.where, p.reason) for p in check_endings(bad, CALENDAR)] == [
        ("endings.day", "not_played_day"), ("endings.endings[9].patrons[0]", "not_patron"),
        ("endings.endings[10]", "duplicate_ending"), ("endings.endings[11]", "duplicate_ending"),
        ("endings.endings[12].patrons[0]", "unknown_id")]


def test_the_coming_line_parses_and_names_a_line():
    endings = endings_from_data({**_with(), "coming": {"line": "no_such_line", "days": 28}}, "endings")
    assert endings.coming is not None and endings.last_day == DAY - 1
    good = replace(CONTENT, days=placed_on(DAY))
    planted = replace(good, endings=endings)
    assert [(p.where, p.reason) for p in check_endings(planted, CALENDAR)] == [("endings.coming.line", "unknown_id")]
    with pytest.raises(ContentFormatError) as raised:
        endings_from_data({**_with(), "coming": {"line": "x", "days": 0}}, "endings")
    assert (raised.value.where, raised.value.reason) == ("endings.coming.days", "bad_value")


def test_a_when_on_an_ending_parses_alone_and_beside_another_condition():
    scene = scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft",
                             "when": [{"ending": "shop", "is": ["few"]}, {"beat": "b", "is": ["seen"]}]})
    assert scene.when is not None
    assert [(c.ending, c.beat, c.states) for c in scene.when.conditions] == [("shop", None, ("few",)), (None, "b", ("seen",))]


def test_a_scene_shows_ebba_s_list_only_when_it_says_so():
    base: dict[str, object] = {"id": "s", "cast": [], "lines": [], "source": "draft"}
    assert (scene_from_data(base).shows_list, scene_from_data({**base, "shows_list": True}).shows_list) == (False, True)
    with pytest.raises(ContentFormatError):
        scene_from_data({**base, "shows_list": "yes"})


def test_a_when_on_an_ending_names_a_real_ending_and_its_colourings_on_or_after_its_day():
    content = replace(CONTENT, days=placed_on(DAY - 1), scenes=(Scene("s", (), (), "draft"),))
    def problems(when: When, is_visit: bool = False, c: Any = content) -> list[tuple[str, str]]:
        return [(p.where, p.reason) for p in ending_when(c, "w", when, "s", is_visit)]
    assert problems(When(None, ("few",), ending="shop"), c=replace(content, days=placed_on(DAY))) == []
    assert problems(When(None, ("few",), ending="nope")) == [("w.ending", "unknown_id")]
    assert problems(When(None, ("light", "years"), ending="thin")) == [("w", "before_ending")]
    assert problems(When(None, ("light",), ending="shop")) == [("w.is[0]", "unknown_state"), ("w", "before_ending")]
    assert problems(When(None, ("few",), ending="shop"), True, replace(content, days=placed_on(DAY))) == [
        ("w.is[0]", "unsettled_state")]
    assert problems(When(None, ("few",), ending="shop"), c=replace(content, endings=None)) == [("w.ending", "unknown_id")]


def test_a_when_on_an_ending_s_door_names_someone_who_can_stand_there():
    content = replace(CONTENT, days=placed_on(DAY), scenes=(Scene("s", (), (), "draft"),))
    def problems(when: When, is_visit: bool = False) -> list[tuple[str, str]]:
        return [(p.where, p.reason) for p in ending_when(content, "w", when, "s", is_visit)]
    assert problems(When(None, ("b", "d"), door="a_own")) == [] and problems(When(None, ("none",), door="ab_mix")) == []
    assert problems(When(None, ("b",), door="nope")) == [("w.door", "unknown_id")]
    assert problems(When(None, ("a", "r", "none"), door="a_own")) == [
        ("w.is[0]", "unknown_state"), ("w.is[1]", "unknown_state"), ("w.is[2]", "unknown_state")]
    assert problems(When(None, ("b",), door="shop")) == [("w.is[0]", "unknown_state")]
    assert problems(When(None, ("b",), door="a_own"), True) == [("w.is[0]", "unsettled_state")]
    scene = scene_from_data({"id": "s", "cast": [], "lines": [], "source": "draft", "when": {"door": "a_own", "is": ["b"]}})
    assert scene.when is not None and (scene.when.door, scene.when.states) == ("a_own", ("b",))
