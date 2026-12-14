"""Lettice's price line over the cups, in both openings: her own plain line when the shopkeeper burnt her brother out of
her memory, the line about the shopkeeper's own memory in every other result `lettice_forget` can leave, so no save
hears neither or both (docs/decisions/endings.md, "The patron who trusts you most picks the ending": exactly one clause for every
result the shipped visit can leave)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Visit, When, new_game
from gotobeds_app.engine.counter.news import opening_lines
from gotobeds_app.services import shipped
from tests.ending_contract.shipped_walk import results_of

WORLD = shipped().world()
OPENINGS = ("lettice_offers_cups", "lettice_cups_again")
PRICES = ("lettice_cups_price", "lettice_cups_price_yours")
STANDING = [*results_of("lettice_forget"), "unmet", "owed"]
"""Every result the shipped visit can leave, and the two standings a beat without a result can have."""


def _said(visit: Visit, standing: str) -> list[str]:
    """The price lines `visit`'s opening says when `lettice_forget` stands `standing` (`counter/news.py`)."""
    results = () if standing == "unmet" else (("lettice_forget", standing),)
    return [x for x in opening_lines(replace(new_game(1, WORLD), results=results), WORLD, visit) if x in PRICES]


@pytest.mark.parametrize("opening", OPENINGS)
def test_each_result_hears_exactly_one_price_line(opening: str) -> None:
    visit = WORLD.content.visit_by_id[opening]
    assert "brother_burnt" in STANDING and len(STANDING) >= 6
    assert {s: _said(visit, s) for s in STANDING} == {
        s: ["lettice_cups_price" if s == "brother_burnt" else "lettice_cups_price_yours"] for s in STANDING}


@pytest.mark.parametrize("opening", OPENINGS)
def test_the_opening_says_the_price_line_in_its_place(opening: str) -> None:
    visit = WORLD.content.visit_by_id[opening]
    for result in ("brother_burnt", "declined", "none", "left"):
        state = replace(new_game(1, WORLD), results=(("lettice_forget", result),))
        lines = opening_lines(state, WORLD, visit)
        said = [x for x in lines if x in PRICES]
        assert said == [PRICES[0] if result == "brother_burnt" else PRICES[1]], result
        assert lines.index(said[0]) == len(lines) - 2


def test_a_planted_overlap_in_the_split_is_caught() -> None:
    visit = WORLD.content.visit_by_id["lettice_offers_cups"]
    wide = When("lettice_forget", ("brother_burnt", "left"))
    cut = tuple(wide if x == "lettice_cups_price" else w for x, w in zip(visit.opening, visit.opening_when, strict=True))
    assert _said(visit, "left") == ["lettice_cups_price_yours"]
    assert _said(replace(visit, opening_when=cut), "left") == ["lettice_cups_price"]
