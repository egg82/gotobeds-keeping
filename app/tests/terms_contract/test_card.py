"""Every price choice in the content is read by the one terms card from fields: each term, in every reply that offers
it, becomes a `TermView` whose kind says which row of the card it fills and whose figures are what that row shows."""
import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.api.views.wall.ledger import ledger_view
from gotobeds_app.api.views.terms import term_view
from gotobeds_app.services import shipped
from tests.guided import unheld

WORLD = shipped().world()
PRICES = [(v.id, o, t) for v in WORLD.content.visits for o, r in v.on_outcome.items() for t in r.terms]


def test_the_walk_sees_every_price_choice() -> None:
    assert {v for v, _, _ in PRICES} >= {"bryony_keep_gran", "bryony_keep_cottage", "bryony_asks_seventeen", "wat_kit_renewal",
                                         "abner_maud_yesterday"}
    assert {t.kind for _, _, t in PRICES} == {"rarity", "secret", "nothing"}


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


def test_every_price_choice_offers_nothing_as_its_last_row() -> None:
    for visit in WORLD.content.visits:
        for outcome, reply in visit.on_outcome.items():
            assert not reply.terms or reply.terms[-1].kind == "nothing", f"{visit.id}:{outcome}"


@pytest.mark.parametrize("pick", ["bryony_asked", "you_asked"])
def test_both_of_bryonys_picks_ask_the_same_card_at_the_counter(pick: str) -> None:
    state = _at_keep_gran()
    asked = engine.apply(state, engine.Choose("bryony_keep_gran", pick), WORLD)
    view = counter_view(asked, WORLD)
    assert view is not None and view.beat == "bryony_keep_gran" and view.terms is not None
    assert [(t.kind, [h.id for h in t.brings]) for t in view.terms] == [("rarity", ["sundew"]), ("nothing", [])]
    assert all(e.terms == [] for e in ledger_view(asked, WORLD)), "asked at the counter, not from the wall"


_KEPT: list[engine.State] = []


def _at_keep_gran() -> engine.State:
    if not _KEPT:
        state = engine.new_game(1, WORLD)
        while engine.counter(state, WORLD) != "bryony_keep_gran":
            state = engine.apply(state, unheld(state, WORLD, engine.EndSlot()), WORLD)
        _KEPT.append(state)
    return _KEPT[0]
