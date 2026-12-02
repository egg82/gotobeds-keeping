"""A visit that hands over a remedy names a return scene of its own, which the engine places when a remedy is set aside
for it (`content/returns/checks.py`)."""
import pytest

from tests.content_contract.build import GONE, Data, content, data, listing, put, returning

OWES = ("visits", 0, "on_outcome", "o_tea", "hands_over")


def owing() -> Data:
    return put(returning(data()), OWES, "balm")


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
]


@pytest.mark.parametrize("fault", CHECKS, ids=lambda f: f[0])
def test_a_planted_bad_return_fails_the_checks(fault: tuple[str, Data, list[tuple[str, str]]]) -> None:
    _, d, expected = fault
    assert [(w, r) for w, r, _ in listing(d)] == expected
