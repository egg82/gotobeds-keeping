"""Every price choice in the content is read by the one terms card from fields: each term, in every reply that offers
it, becomes a `TermView` whose kind says which row of the card it fills and whose figures are what that row shows."""
import pytest

from gotobeds_app import engine
from gotobeds_app.api.views.terms import term_view
from gotobeds_app.services import shipped

WORLD = shipped().world()
PRICES = [(v.id, o, t) for v in WORLD.content.visits for o, r in v.on_outcome.items() for t in r.terms]


@pytest.mark.parametrize(("visit", "outcome", "term"), PRICES, ids=[f"{v}:{o}:{t.id}" for v, o, t in PRICES])
def test_a_price_choice_fills_its_card_row_from_its_fields(visit: str, outcome: str, term: engine.Term) -> None:
    view = term_view(engine.new_game(1, WORLD), WORLD, term)
    assert view.kind == term.kind and view.name == term.name
    if term.kind == "rarity":
        assert [h.id for h in view.brings] == [item for item, _ in term.brings] and view.page is None
        assert all(h.held_after - h.held_now > 0 for h in view.brings)
    elif term.kind == "secret":
        assert view.page and not view.brings
    else:
        assert not view.brings and view.page is None
