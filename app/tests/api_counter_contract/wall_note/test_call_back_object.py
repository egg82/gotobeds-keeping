"""A calling back owed names what the patron left with the shop on its wall note (`LedgerView.left_with_you`, from the
visit's reply: #1100); a remedy owed leaves it unset."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.ledger import LedgerView, ledger_entry
from gotobeds_app.services import shipped

WORLD = shipped().world()


def entry(owed: engine.Open) -> LedgerView:
    state = replace(engine.new_game(1, WORLD), day=150, slot=engine.Slot.MORNING, stock=(), ledger=(owed,))
    return ledger_entry(state, WORLD, owed.visit, owed.due)


def test_a_calling_back_owed_names_what_was_left_with_the_shop() -> None:
    assert entry(engine.Open("wat_teaches_calling", 153, calls="wat_browband")).left_with_you == "the mare's browband"


def test_a_remedy_owed_leaves_it_unset() -> None:
    assert entry(engine.Open("bryony_gran_tired", 153, owes="sleep_tea", outcome="bryony_sleep_tea")).left_with_you is None
