"""The grimoire's content format (engine/content/parse_grimoire.py) and an ingredient's `tags`."""
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, Made, When, Used, content_from_data, grimoire_from_data

from tests.grimoire_contract import build as gb


def fault(data: Any) -> tuple[str, str]:
    with pytest.raises(ContentFormatError) as raised:
        grimoire_from_data(data, "grimoire")
    return raised.value.where, raised.value.reason


def one(**changes: Any) -> dict[str, Any]:
    e = {**gb.entry("e1"), **changes}
    return {"tags": gb.TAGS, "entries": [e]}


def test_an_entry_parses_with_its_page_hand_kind_and_learned() -> None:
    g = grimoire_from_data({"tags": gb.TAGS, "entries": [
        gb.entry("a"), gb.entry("b", {"beat": "d_plain", "is": ["cured_a"]}, kind="guess"),
        gb.entry("c", {"trust": "wilf", "is": ["close"]}, closes="b"), gb.entry("d", {"used": "salt"}),
        gb.entry("e", {"recipe": "r_tonic"})]})
    a, b, c, d, e = g.entries
    assert (a.about, a.hand, a.kind, a.learned, a.closes) == (("ingredient", "salt"), "mine", "fact", None, None)
    assert b.learned == When("d_plain", ("cured_a",)) and b.kind == "guess"
    assert c.learned == When(None, ("close",), trust="wilf") and c.closes == "b"
    assert d.learned == Used("salt") and e.learned == Made("r_tonic")
    assert [t.id for t in g.tags] == ["warming", "binding"]


@pytest.mark.parametrize(("changes", "where", "reason"), [
    ({"about": {"ingredient": "salt", "villager": "wilf"}}, "grimoire.entries[0].about", "conflicting_fields"),
    ({"about": {}}, "grimoire.entries[0].about", "missing_field"),
    ({"about": {"ring": "x"}}, "grimoire.entries[0].about.ring", "unknown_field"),
    ({"hand": "bryony"}, "grimoire.entries[0].hand", "bad_value"),
    ({"kind": "rumour"}, "grimoire.entries[0].kind", "bad_value"),
    ({"text": ""}, "grimoire.entries[0].text", "bad_type"),
    ({"learned": {"used": "salt", "is": ["x"]}}, "grimoire.entries[0].learned.is", "unknown_field"),
    ({"learned": {"recipe": "r_tonic", "is": ["x"]}}, "grimoire.entries[0].learned.is", "unknown_field"),
    ({"learned": {"recipe": ""}}, "grimoire.entries[0].learned.recipe", "bad_type"),
    ({"learned": {"beat": "d", "trust": "w", "is": ["x"]}}, "grimoire.entries[0].learned", "conflicting_fields"),
    ({"learned": {"beat": "d", "is": []}}, "grimoire.entries[0].learned.is", "bad_value"),
    ({"closes": 3}, "grimoire.entries[0].closes", "bad_type"),
])
def test_a_bad_entry_names_its_fault(changes: dict[str, Any], where: str, reason: str) -> None:
    assert fault(one(**changes)) == (where, reason)


def test_repeated_ids_are_duplicates() -> None:
    twice = {"tags": gb.TAGS, "entries": [gb.entry("e"), gb.entry("e")]}
    assert fault(twice) == ("grimoire.entries[1].id", "duplicate_id")
    assert fault({"tags": [*gb.TAGS, gb.TAGS[0]], "entries": []}) == ("grimoire.tags[2].id", "duplicate_id")


def test_the_grimoire_is_optional_and_an_ingredient_may_carry_tags() -> None:
    data = gb.content_data([])
    del data["grimoire"]
    content = content_from_data(data)
    assert content.grimoire.entries == () and content.ingredients[0].tags == ("warming",)
    data["ingredients"][0]["tags"] = []
    with pytest.raises(ContentFormatError) as raised:
        content_from_data(data)
    assert (raised.value.where, raised.value.reason) == ("ingredients[0].tags", "bad_value")
