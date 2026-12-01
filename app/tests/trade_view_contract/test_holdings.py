"""A trade's holdings: what the shop holds of each thing now and after, and the known remedies that use it."""
from dataclasses import replace

from gotobeds_app.api.counter_views import trade_view
from gotobeds_app.engine import Slot, State, World, known_recipes

from tests.make_contract import build as mb
from tests.visits_contract import build as vb


def holdings(w: World, state: State, beat: str = "t_a") -> dict[str, tuple[int, int, list[str]]]:
    visit = next(v for v in w.content.visits if v.id == beat)
    view = trade_view(state, w, visit)
    assert view.holdings, "the trade reports its holdings"
    return {h.id: (h.held_now, h.held_after, [r.id for r in h.used_in]) for h in view.holdings}


def at_trade(w: World) -> State:
    return vb.to_counter(vb.start(w), w, "t_a")


def test_each_offer_and_want_counts_now_and_after_and_names_the_remedies_known_to_use_it() -> None:
    w = mb.world()  # salt 3, moss 0, tonic 0, tea 1: the trade pays the tea
    assert holdings(w, at_trade(w)) == {
        "salt": (3, 4, ["tonic", "balm"]), "moss": (0, 1, ["balm"]), "tonic": (0, 0, []), "tea": (1, 0, [])}


def test_the_want_the_trade_takes_is_the_first_held_and_the_rest_stay() -> None:
    w = mb.world({"tonic": 2, "tea": 4})
    h = holdings(w, at_trade(w))
    assert (h["tonic"][:2], h["tea"][:2]) == ((2, 1), (4, 4))


def test_a_remedy_made_by_two_known_recipes_is_named_once() -> None:
    w = mb.world()  # r_bighours and r_salt9 both make balm; salt feeds r_tonic and r_salt9
    assert holdings(w, at_trade(w))["salt"][2] == ["tonic", "balm"]


def test_only_recipes_known_by_now_count() -> None:
    w = mb.world()
    now = at_trade(w)
    assert "r_late" in {r.id for r in w.content.recipes}, "control: the recipe exists"
    assert "r_late" not in {r.id for r in known_recipes(now, w)}
    later = replace(now, day=2, slot=Slot.AFTERNOON)
    assert "r_late" in {r.id for r in known_recipes(later, w)}


def test_a_trade_that_cannot_be_taken_changes_nothing() -> None:
    w = mb.world({"tonic": 0, "tea": 0})
    state = at_trade(w)
    h = holdings(w, state)
    assert all(now == after for now, after, _ in h.values())
    assert trade_view(state, w, next(v for v in w.content.visits if v.id == "t_a")).takeable is False


def test_no_hours_left_changes_nothing_either() -> None:
    w = mb.world()
    state = replace(at_trade(w), hours_left=0)
    assert trade_view(state, w, next(v for v in w.content.visits if v.id == "t_a")).takeable is False
    assert all(now == after for now, after, _ in holdings(w, state).values())
