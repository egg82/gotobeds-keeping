"""What the let-it-go confirm is told (`api/views/wall/let_go.py`): only a patron's promise is broken by letting it go; an ordinary
customer is told so and only goes without (docs/decisions/trade.md, "Letting someone go is expected")."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.wall.let_go import let_go_view
from gotobeds_app.services import shipped

WORLD = shipped().world()
POOL = "ivy_stomach_chill"


def owing(visit: str, outcome: str) -> engine.State:
    state = replace(engine.new_game(1, WORLD), day=17, slot=engine.Slot.MORNING)
    return replace(state, ledger=(engine.Open(visit, 24, "warm_ginger", outcome),))


def test_a_pool_customers_promise_is_not_broken_and_the_view_says_they_are_ordinary() -> None:
    view = let_go_view(owing(POOL, "gave_ginger"), WORLD, POOL, promised_only=True)
    assert view is not None and view.ordinary_customer and not view.promise_broken


def test_a_patrons_promise_is_broken_and_they_are_not_ordinary() -> None:
    kit = engine.Open("wat_kit_grow", 100, outcome="wat_release_kit", releases="kit_whole")
    state = replace(engine.new_game(1, WORLD), ledger=(kit,), day=95, slot=engine.Slot.AFTERNOON)
    view = let_go_view(state, WORLD, kit.visit, promised_only=True)
    assert view is not None and view.promise_broken and not view.ordinary_customer
