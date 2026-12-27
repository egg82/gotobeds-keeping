"""The grimoire's content format (engine/content/parse_grimoire.py) and an ingredient's `tags`."""
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, content_from_data, grimoire_from_data

from tests.grimoire_contract import build as gb


def fault(data: Any) -> tuple[str, str]:
    with pytest.raises(ContentFormatError) as raised:
        grimoire_from_data(data, "grimoire")
    return raised.value.where, raised.value.reason


def one(**changes: Any) -> dict[str, Any]:
    e = {**gb.entry("e1"), **changes}
    return {"tags": gb.TAGS, "entries": [e]}


@pytest.mark.parametrize(("changes", "where", "reason"), [
    ({"about": {"ingredient": "salt", "villager": "wilf"}}, "grimoire.entries[0].about", "conflicting_fields"),
    ({"about": {}}, "grimoire.entries[0].about", "missing_field"),
    ({"about": {"ring": "x"}}, "grimoire.entries[0].about.ring", "unknown_field"),
    ({"hand": "bryony"}, "grimoire.entries[0].hand", "bad_value"),
    ({"kind": "rumour"}, "grimoire.entries[0].kind", "bad_value"),
    ({"learned": {"used": "salt", "is": ["x"]}}, "grimoire.entries[0].learned.is", "unknown_field"),
    ({"learned": {"beat": "d", "trust": "w", "is": ["x"]}}, "grimoire.entries[0].learned", "conflicting_fields"),
    ({"learned": {"beat": "d", "is": []}}, "grimoire.entries[0].learned.is", "bad_value"),
])
def test_a_bad_entry_names_its_fault(changes: dict[str, Any], where: str, reason: str) -> None:
    assert fault(one(**changes)) == (where, reason)


def test_repeated_ids_are_duplicates() -> None:
    twice = {"tags": gb.TAGS, "entries": [gb.entry("e"), gb.entry("e")]}
    assert fault(twice) == ("grimoire.entries[1].id", "duplicate_id")
    assert fault({"tags": [*gb.TAGS, gb.TAGS[0]], "entries": []}) == ("grimoire.tags[2].id", "duplicate_id")


def test_an_ingredients_tags_are_never_an_empty_list() -> None:
    data = gb.content_data([])
    data["ingredients"][0]["tags"] = []
    with pytest.raises(ContentFormatError) as raised:
        content_from_data(data)
    assert (raised.value.where, raised.value.reason) == ("ingredients[0].tags", "bad_value")
