"""A make nothing owes never holds a slot open (docs/decisions.md, "Every played day is worth playing"): an empty slot
passes on its own even when something could be made, unless the ledger owes what it makes. Wilf's eel is kept, so salting
it makes nothing, and holding one beside salt kept every later empty slot open (#360)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Open, Slot, makeable, new_game
from gotobeds_app.engine.passing.empty import passes
from gotobeds_app.services import shipped

WORLD = shipped().world()
UNPLAYED = 3
"""A day with no beats, after salting is known (day 2's afternoon) and before the next played day."""


def on_unplayed_morning(stock: tuple[tuple[str, int], ...], ledger: tuple[Open, ...] = ()):
    start = new_game(1, WORLD)
    return replace(start, day=UNPLAYED, slot=Slot.MORNING, stock=stock, ledger=ledger)


@pytest.mark.xfail(strict=True, reason="#360: a make nothing owes still holds the slot open")
def test_a_kept_eel_beside_salt_no_longer_holds_an_empty_morning_open():
    state = on_unplayed_morning((("cold_eel", 1), ("salt", 1)))
    assert [r.id for r in makeable(state, WORLD)] == ["salt_eel"]
    assert passes(state, WORLD)


def test_a_remedy_the_ledger_owes_still_holds_the_morning_while_it_can_be_made():
    owed = Open("bryony_gran_tired", due=UNPLAYED + 2, owes="sleep_tea", outcome="sleep_tea")
    state = on_unplayed_morning((("valerian", 1),), (owed,))
    assert "sleep_tea" in [r.id for r in makeable(state, WORLD)]
    assert not passes(state, WORLD)
