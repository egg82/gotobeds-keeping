"""A day-4 recipe the pool can owe early is known from the first accepted promise that owes its remedy (docs/decisions/
counter.md, "A recipe is known from a day or from a beat"): seed 19 draws Ivy's bad stomach on day 1's morning, and
promising her barley water puts its card in the mortar at once, its needs naming the cart."""
from gotobeds_app import engine
from gotobeds_app.api.stock_views import recipes_view
from gotobeds_app.services import shipped
from tests.guided import unheld

LIB = shipped()
W = LIB.world()


def _at_ivy() -> engine.State:
    state = engine.new_game(19, W)
    while engine.counter(state, W) != "ivy_stomach_bad":
        assert state.day == 1
        state = engine.apply(state, unheld(state, W, engine.Next()), W)
    return state


def _barley(state: engine.State) -> engine.Serve:
    case = LIB.cases[W.content.visit_by_id["ivy_stomach_bad"].case or ""]
    condition = next(c for c, remedies in case.treats.items() if "barley_water" in remedies)
    return engine.Serve("ivy_stomach_bad", condition, "barley_water")


def test_promising_barley_water_on_day_one_shows_its_card_with_the_cart_in_its_needs():
    state = _at_ivy()
    assert "barley_water" not in {r.id for r in engine.known_recipes(state, W)}
    after = engine.apply(state, _barley(state), W)
    assert [o.owes for o in after.ledger if o.visit == "ivy_stomach_bad"] == ["barley_water"]
    card = next(r for r in recipes_view(after, W) if r.id == "barley_water")
    assert card.owed_to[0].visit == "ivy_stomach_bad"
    assert any(s.kind == "event" for n in card.missing for s in n.sources)


def test_a_diagnosis_that_promises_nothing_leaves_the_day_four_recipes_unknown():
    state = _at_ivy()
    case_id = W.content.visit_by_id["ivy_stomach_bad"].case or ""
    case = LIB.cases[case_id]
    owing = {o for o, reply in W.content.visit_by_id["ivy_stomach_bad"].on_outcome.items() if reply.hands_over is not None}
    serve = next(engine.Serve("ivy_stomach_bad", c, r) for c, rs in case.treats.items() for r in rs
                 if W.cases[case_id].outcomes()[r] not in owing)
    after = engine.apply(state, serve, W)
    assert not {r.id for r in engine.known_recipes(after, W)} & {"barley_water", "warm_ginger", "goose_fat_rub"}
