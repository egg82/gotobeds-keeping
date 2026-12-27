"""End asks while a promise due today can still be kept (docs/decisions/days.md, "A slot with nothing more in it closes on a
vignette, and the odd one is off"): `EndSlotPreviewView.due_today`, over the shipped year."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.views.end_slot import EndSlotPreviewView, end_slot_view
from gotobeds_app.services import shipped

W = shipped().world()
AMOS, IVY = "amos_hands_chilblains", "ivy_hands_chilblains"
OINTMENT = "camphor_ointment"
RECIPE = engine.recipe_for(W, OINTMENT)
assert RECIPE is not None
INPUTS = RECIPE.inputs
HOURS = RECIPE.hours[0]


def owed(visit: str, due: int, aside: bool = False) -> engine.Open:
    replies = W.content.visit_by_id[visit].on_outcome
    return engine.Open(visit, due, owes=OINTMENT, outcome=next(o for o, r in replies.items() if r.hands_over == OINTMENT), set_aside=aside)


def at(*ledger: engine.Open, slot: engine.Slot = engine.Slot.MORNING, hours: int = 3,
       stock: tuple[tuple[str, int], ...] = INPUTS) -> engine.State:
    """Day 12 with nobody left at the counter in `slot`."""
    state = replace(engine.new_game(1, W), day=12, slot=slot, hours_left=hours, stock=tuple(sorted(stock)), ledger=ledger)
    while engine.counter(state, W) is not None:
        state = replace(state, beat=state.beat + 1)
    return state


def due(view: EndSlotPreviewView) -> list[tuple[str, str]]:
    return [(d.visit, d.how) for d in view.due_today]


def test_the_players_case_asks_with_hours_and_not_without() -> None:
    ledger = (owed(AMOS, 12), owed(IVY, 13))
    asks, late = end_slot_view(at(*ledger), W), end_slot_view(at(*ledger, hours=0), W)
    assert due(asks) == [(AMOS, "make")] and asks.due_today_all and asks.lets_go
    assert due(late) == [] and late.due_today_all


@pytest.mark.parametrize("state", [at(owed(AMOS, 13)), at(owed(AMOS, 12, aside=True)), at(owed(AMOS, 12), stock=()),
                                   at(owed(AMOS, 12), slot=engine.Slot.NIGHT)], ids=["tomorrow", "aside", "no input", "night"])
def test_nothing_is_asked_when_nothing_can_be_done(state: engine.State) -> None:
    assert due(end_slot_view(state, W)) == []


def test_one_on_the_shelf_is_set_aside_even_at_night() -> None:
    assert due(end_slot_view(at(owed(AMOS, 12), slot=engine.Slot.NIGHT, hours=0, stock=((OINTMENT, 1),)), W)) == [(AMOS, "set_aside")]


def test_two_that_need_the_same_stock_are_each_named_and_not_both() -> None:
    both = (owed(AMOS, 12), owed(IVY, 12))
    one = end_slot_view(at(*both, hours=6), W)
    assert due(one) == [(AMOS, "make"), (IVY, "make")] and not one.due_today_all
    shelf = end_slot_view(at(*both, hours=6, stock=(*INPUTS, (OINTMENT, 1))), W)
    assert due(shelf) == [(AMOS, "set_aside"), (IVY, "set_aside")] and shelf.due_today_all


def test_what_it_says_can_be_done_is_accepted_and_ending_is_too() -> None:
    state = at(owed(AMOS, 12))
    assert RECIPE is not None and due(end_slot_view(state, W)) == [(AMOS, "make")]
    assert engine.apply(state, engine.Make(RECIPE.id, AMOS), W).ledger[0].set_aside
    assert engine.apply(state, engine.EndSlot(), W).slot is engine.Slot.AFTERNOON
