"""What the supplies sheet is told of a want held for an open promise (`api/views/sourcing.py`): each such want with the
promise's villager and work (`held_for`), so the pay picker names it before the player commits, and `held_back` when a
source naming no payment is refused for it. Lettice's bundle binds a sage and a bog myrtle, the two the shop holds."""
from dataclasses import replace

from gotobeds_app.api.views.sourcing import SourcingView, sourcing_view
from gotobeds_app.engine import Open, Slot, State, new_game

from tests.sim_contract.lib import library

SHIPPED = library().world()


def _ginger(*stock: tuple[str, int]) -> SourcingView:
    ledger = (Open("lettice_forget", 51, outcome="lettice_forget_owed", forgets="lettice_brother"),)
    state: State = replace(new_game(1, SHIPPED), day=47, slot=Slot.AFTERNOON, hours_left=4, ledger=ledger, stock=stock)
    return next(v for v in sourcing_view(state, SHIPPED) if v.id == "cart_ginger")


def test_lettice_s_myrtle_is_named_with_her_forgetting_and_a_spare_sage_is_not() -> None:
    view = _ginger(("bog_myrtle", 1), ("sage", 2))
    villager = SHIPPED.content.visit_by_id["lettice_forget"].villager
    assert [(h.item.id, h.villager.id, h.work, h.remedy) for h in view.held_for] == [("bog_myrtle", villager, "forgetting", None)]
    assert view.takeable and not view.held_back, "a second sage is free to pay with"


def test_with_only_her_herbs_held_the_lot_is_held_back() -> None:
    view = _ginger(("bog_myrtle", 1), ("sage", 1))
    assert not view.takeable and view.held_back


def test_a_spare_myrtle_is_held_for_no_one() -> None:
    view = _ginger(("bog_myrtle", 2))
    assert view.held_for == [] and view.takeable and not view.held_back


def test_nothing_held_is_not_held_back() -> None:
    view = _ginger()
    assert view.held_for == [] and not view.takeable and not view.held_back
