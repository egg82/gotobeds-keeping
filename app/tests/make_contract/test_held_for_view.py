"""What the mortar sheet is told of an input held for an open promise (`api/stock_views.py`, `RecipeView.held_for`): the
same `HeldForView` the supplies sheet carries, so a Make that would spend Lettice's sage is seen before it is committed.
Lettice's bundle binds a sage and a bog myrtle; the linctus takes a sage and a honey."""
from dataclasses import replace

from gotobeds_app.api.stock_views import RecipeView, recipes_view
from gotobeds_app.engine import Open, Slot, State, new_game

from tests.sim_contract.lib import library

SHIPPED = library().world()
LETTICE = SHIPPED.content.visit_by_id["lettice_forget"].villager


def _linctus(*stock: tuple[str, int], ledger: tuple[Open, ...] | None = None) -> RecipeView:
    owed = (Open("lettice_forget", 51, outcome="lettice_forget_owed", forgets="lettice_brother"),)
    state: State = replace(new_game(1, SHIPPED), day=47, slot=Slot.AFTERNOON, hours_left=4,
                           ledger=owed if ledger is None else ledger, stock=stock)
    return next(v for v in recipes_view(state, SHIPPED) if v.id == "linctus")


def test_a_make_that_spends_the_sage_her_forgetting_needs_names_her() -> None:
    view = _linctus(("honey", 1), ("sage", 1), ("bog_myrtle", 1))
    assert [(h.item.id, h.villager.id, h.work, h.remedy) for h in view.held_for] == [("sage", LETTICE, "forgetting", None)]


def test_a_spare_sage_is_held_for_no_one() -> None:
    assert _linctus(("honey", 1), ("sage", 2), ("bog_myrtle", 1)).held_for == []


def test_nothing_owed_holds_nothing() -> None:
    assert _linctus(("honey", 1), ("sage", 1), ledger=()).held_for == []


def test_a_make_for_the_promise_that_needs_the_sage_is_not_held_against_itself() -> None:
    ledger = (Open("lettice_forget", 51, outcome="lettice_forget_owed", owes="linctus"),)
    assert _linctus(("honey", 1), ("sage", 1), ledger=ledger).held_for == []
