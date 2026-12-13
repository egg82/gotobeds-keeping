"""Check 1, references: every id a line, ingredient, visit or scene names must exist."""
from typing import Any

import pytest

from tests.content_contract.build import data, listing, put

Fault = tuple[tuple[str | int, ...], Any, list[tuple[str, str]]]  # (where to plant, value, the (where, reason) problems)

UNKNOWN: list[Fault] = [
    (("ingredients", 1, "from", 1, "event"), "no_such_event", [("ingredients[1].from[1]", "unknown_id")]),
    (("ingredients", 1, "from", 2, "villager"), "nobody", [("ingredients[1].from[2]", "unknown_id")]),
    (("visits", 0, "case"), "no_case", [("visits[0].case", "unknown_id")]),
    (("visits", 0, "opening", 0), "no_line", [("visits[0].opening[0]", "unknown_id")]),
    (("visits", 1, "opening", 0), "no_line", [("visits[1].opening[0]", "unknown_id")]),
    (("visits", 1, "offers", 0), "no_ingredient", [("visits[1].offers[0]", "unknown_id")]),
    (("visits", 1, "wants", 0), "no_remedy", [("visits[1].wants[0]", "unknown_id")]),
    (("scenes", 0, "cast", 1), "nobody", [("scenes[0].cast[1]", "unknown_id")]),
    (("scenes", 0, "lines", 1), "no_line", [("scenes[0].lines[1]", "unknown_id")]),
    (("villagers", 0, "news"), [{"line": "no_line", "when": {"years": "spent", "is": ["plain"]}, "tag": "ordinary"}],
     [("villagers[0].news[0].line", "unknown_id")]),
]


@pytest.mark.parametrize("fault", UNKNOWN, ids=lambda f: f[2][0][0])
def test_an_unknown_id_is_reported_at_the_field_and_index_that_names_it(fault: Fault) -> None:
    path, value, expected = fault
    got = [(w, r) for w, r, _ in listing(put(data(), path, value))]
    assert all(item in got for item in expected)
    assert [g for g in got if g[1] == "unknown_id"] == expected


def test_an_unknown_line_speaker_is_reported_at_the_lines_speaker() -> None:
    got = listing(put(data(), ("lines", 1, "speaker"), "nobody"))
    assert ("lines[1].speaker", "unknown_id", ()) in got


def test_the_shop_is_a_known_speaker() -> None:
    assert listing(data()) == []
    d = put(data(), ("lines", 6, "speaker"), "shop")
    assert listing(d) == []


def test_a_trade_supply_naming_an_unknown_villager_is_reported_at_the_supply() -> None:
    got = listing(put(data(), ("ingredients", 0, "from", 0, "villager"), "nobody"))
    assert ("ingredients[0].from[0]", "unknown_id", ()) in got


def test_shop_is_not_a_villager_for_a_supply_or_a_visit_or_a_scene_cast() -> None:
    for path, where in [(("ingredients", 1, "from", 2, "villager"), "ingredients[1].from[2]"),
                        (("visits", 0, "villager"), "visits[0].villager"),
                        (("scenes", 0, "cast", 1), "scenes[0].cast[1]")]:
        assert (where, "unknown_id", ()) in listing(put(data(), path, "shop"))


def test_an_unknown_visit_villager_is_reported_at_the_visit() -> None:
    got = listing(put(data(), ("visits", 1, "villager"), "nobody"))
    assert ("visits[1].villager", "unknown_id", ()) in got


def test_an_unknown_reply_line_is_reported_under_its_outcome_id() -> None:
    d = put(data(), ("visits", 0, "on_outcome", "o_tonic", "line"), "no_line")
    assert ("visits[0].on_outcome.o_tonic.line", "unknown_id", ()) in listing(d)


def test_an_unknown_request_line_is_reported_at_its_index() -> None:
    assert ("visits[0].request[1]", "unknown_id", ()) in listing(put(data(), ("visits", 0, "request", 1), "no_line"))


def test_offers_name_ingredients_and_wants_name_counter_remedies_not_each_other() -> None:
    swapped = put(put(data(), ("visits", 1, "offers", 0), "balm"), ("visits", 1, "wants", 0), "mint")
    got = listing(swapped)
    assert ("visits[1].offers[0]", "unknown_id", ()) in got
    assert ("visits[1].wants[0]", "unknown_id", ()) in got


def test_an_event_supply_is_checked_against_the_calendars_events_not_its_feasts() -> None:
    d = put(data(), ("ingredients", 1, "from", 1, "event"), "fest")
    assert ("ingredients[1].from[1]", "unknown_id", ()) in listing(d)


def test_every_calendar_event_id_is_accepted_for_an_event_supply() -> None:
    for event in ("carter", "market"):
        assert listing(put(data(), ("ingredients", 1, "from", 1, "event"), event)) == []


def test_each_line_of_a_scenes_want_must_name_a_line() -> None:
    want = {"recipe": "r_salve", "event": "carter", "line": "shop_says", "come": "shop_says", "now": "shop_says",
            "later": "shop_says", "short": "shop_says", "let_go": "shop_says", "decline": "Leave it"}
    recipe = {"id": "r_salve", "inputs": {"mint": 1}, "hours": [1], "makes": "balm", "known_from": {"day": 1, "slot": "morning"},
              "source": "draft"}
    def wanting(**lines: str):
        return put(put(data(), ("recipes",), [recipe]), ("scenes", 0, "wants"), want | lines)

    assert [p for p in listing(wanting()) if p[0].startswith("scenes[0].wants")] == []
    for field in ("line", "come", "now", "later", "short", "let_go"):
        got = listing(wanting(**{field: "no_line"}))
        assert [p for p in got if p[0].startswith("scenes[0].wants")] == [(f"scenes[0].wants.{field}", "unknown_id", ())]

    assert [p for p in listing(wanting(event="no_event")) if p[0].startswith("scenes[0].wants")] == [
        ("scenes[0].wants.event", "unknown_id", ())]
    eventless = put(put(data(), ("recipes",), [recipe]), ("scenes", 0, "wants"), {k: v for k, v in want.items() if k != "event"})
    assert [p for p in listing(eventless) if p[0].startswith("scenes[0].wants")] == [], "a want may wait on no event"
