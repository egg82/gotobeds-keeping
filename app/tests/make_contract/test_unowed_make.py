"""A make that makes nothing never holds a slot open (docs/decisions/days.md, "Every played day is worth playing").
Wilf's eel is kept, so salting it makes nothing, and holding one beside salt kept every later empty slot open (#360). A
make that makes something still holds the slot, owed or not, since a made remedy also pays for trades."""
from dataclasses import replace

from gotobeds_app.engine import Open, Slot, makeable, new_game
from gotobeds_app.engine.passing.empty import passes
from gotobeds_app.services import shipped

WORLD = shipped().world()
UNPLAYED = 3
"""A day with no beats, after salting is known (day 2's afternoon) and before the next played day."""


def on_unplayed(stock: tuple[tuple[str, int], ...], ledger: tuple[Open, ...] = (), slot: Slot = Slot.MORNING):
    start = new_game(1, WORLD)
    return replace(start, day=UNPLAYED, slot=slot, stock=stock, ledger=ledger)


def test_a_kept_eel_beside_salt_no_longer_holds_an_empty_morning_open():
    state = on_unplayed((("cold_eel", 1), ("salt", 1)))
    assert [r.id for r in makeable(state, WORLD)] == ["salt_eel"]
    assert passes(state, WORLD)


def test_a_remedy_the_ledger_owes_still_holds_an_afternoon_while_it_can_be_made():
    """An afternoon, since any open commission already holds a morning."""
    owed = Open("bryony_gran_tired", due=UNPLAYED + 2, owes="sleep_tea", outcome="sleep_tea")
    state = on_unplayed((("valerian", 1),), (owed,), Slot.AFTERNOON)
    assert "sleep_tea" in [r.id for r in makeable(state, WORLD)]
    assert not passes(state, WORLD)
