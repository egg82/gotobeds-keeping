"""A rumour lands at least once a fortnight from the first week to Martinmas, so the supply calendar's rumoured days
never run dry (`docs/decisions/counter.md`, "The front room's ordinary customers")."""
from gotobeds_app.services import shipped

FORTNIGHT = 14
MARTINMAS = 283
"""The day before the ending is decided (`docs/story/village/almanac.md`, "The months", November)."""


def longest_gap(days: list[int], last: int) -> int:
    seen = sorted({*days, 0, last})
    return max(b - a for a, b in zip(seen, seen[1:]))


def test_the_gap_between_rumours_is_measured_and_can_fail() -> None:
    assert longest_gap([4, 5, 6, 9], MARTINMAS) > FORTNIGHT, "the four first-week rumours alone leave months bare"
    assert longest_gap([10, 24], 24) == 14 and longest_gap([10, 25], 25) == 15


def test_a_rumour_lands_every_fortnight_to_martinmas() -> None:
    days = [r.day for r in shipped().content.rumours]
    assert longest_gap([d for d in days if d <= MARTINMAS], MARTINMAS) <= FORTNIGHT
