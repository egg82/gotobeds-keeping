"""A visit that hands over a remedy names a return scene of its own, which the engine places when a remedy is set aside
for it (`content/returns/checks.py`)."""
import pytest

from tests.content_contract.build import GONE, Data, content, data, listing, put, returning

OWES = ("visits", 0, "on_outcome", "o_tea", "hands_over")


def owing() -> Data:
    return put(returning(data()), OWES, "balm")


def collecting() -> Data:
    return put(owing(), ("scenes", 0, "collects"), "balm")


def test_a_scene_collects_what_its_cast_is_owed() -> None:
    assert content(collecting()).scenes[0].collects == "balm"
    assert listing(collecting()) == []


def test_a_return_scene_parses_and_counts_as_placed() -> None:
    assert content(owing()).visits[0].returns == "ann_back"
    assert listing(owing()) == []


CHECKS: list[tuple[str, Data, list[tuple[str, str]]]] = [
    ("missing", put(owing(), ("visits", 0, "returns"), GONE), [("scenes[1]", "unplaced"), ("visits[0].returns", "no_return")]),
    ("not owed", put(owing(), OWES, GONE), [("visits[0].returns", "return_without_hands_over")]),
    ("no scene", put(owing(), ("visits", 0, "returns"), "nobody"),
     [("visits[0].returns", "unknown_id"), ("scenes[1]", "unplaced"), ("visits[0].returns", "unknown_id")]),
    ("not in cast", put(owing(), ("scenes", 1, "cast"), ["bo"]), [("visits[0].returns", "not_in_cast")]),
    ("with a when", put(owing(), ("scenes", 1, "when"), {"beat": "ann_visit", "is": ["owed"]}), [("scenes[1].when", "return_with_when")]),
    ("collects nothing real", put(collecting(), ("scenes", 0, "collects"), "nobody"), [("scenes[0].collects", "unknown_id")]),
    ("collected by a stranger", put(collecting(), ("scenes", 0, "cast"), ["bo"]), [("scenes[0].collects", "not_a_collector")]),
]


@pytest.mark.parametrize("fault", CHECKS, ids=lambda f: f[0])
def test_a_planted_bad_return_fails_the_checks(fault: tuple[str, Data, list[tuple[str, str]]]) -> None:
    _, d, expected = fault
    assert [(w, r) for w, r, _ in listing(d)] == expected
