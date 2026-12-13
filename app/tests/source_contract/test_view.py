"""The sourcing the state view shows: what comes today, its hours, what it brings and takes, and what the shop holds of
each now and after; nothing outside the afternoon."""
from dataclasses import replace

from gotobeds_app.api.play_views import state_view
from gotobeds_app.api.views.sourcing import SourcingView, sourcing_view
from gotobeds_app.engine import Open, Source, apply, content_from_data

from tests.source_contract import build as sb
from tests.visits_contract import build as vb

W = sb.world()


def _by_id(views: list[SourcingView]) -> dict[str, SourcingView]:
    return {v.id: v for v in views}


def _held(view: SourcingView) -> dict[str, tuple[int, int]]:
    return {h.id: (h.held_now, h.held_after) for h in view.holdings}


def test_nothing_is_shown_outside_the_afternoon() -> None:
    assert sourcing_view(vb.place(W, 2, "morning"), W) == []
    assert state_view(1, vb.place(W, 2, "night"), W).sourcing == []


def test_the_afternoon_shows_what_comes_today_in_content_order() -> None:
    assert [v.id for v in sourcing_view(vb.place(W, 1, "afternoon"), W)] == ["bed", "big"]
    assert [v.id for v in state_view(1, vb.place(W, 2, "afternoon"), W).sourcing] == ["bed", "cart", "big"]


def test_the_cart_says_what_it_brings_takes_and_leaves() -> None:
    cart = _by_id(sourcing_view(vb.place(W, 2, "afternoon"), W))["cart"]
    assert (cart.name, cart.comes_with, cart.hours, cart.takeable) == ("Order from the cart", "Tue", 1, True)
    assert [(b.ingredient.id, b.count) for b in cart.brings] == [("salt", 2)]
    assert [r.id for r in cart.wants] == ["bottle", "tea"]
    assert _held(cart) == {"salt": (0, 2), "bottle": (1, 0), "tea": (0, 0)}


def test_the_herb_bed_comes_with_nothing_and_takes_nothing() -> None:
    bed = _by_id(sourcing_view(vb.place(W, 1, "afternoon"), W))["bed"]
    assert bed.comes_with is None and bed.wants == []
    assert _held(bed) == {"root": (0, 1), "fern": (0, 2)}


def test_the_numbers_shown_are_what_source_does() -> None:
    state = vb.place(W, 2, "afternoon")
    for view in sourcing_view(state, W):
        if not view.takeable:
            continue
        after = apply(state, Source(view.id), W)
        assert state.hours_left - after.hours_left == view.hours
        assert {h.id: after.held(h.id) for h in view.holdings} == {h.id: h.held_after for h in view.holdings}


def test_a_refused_one_shows_nothing_moving() -> None:
    big = _by_id(sourcing_view(vb.place(W, 2, "afternoon"), W))["big"]
    assert big.takeable is False and all(now == after for now, after in _held(big).values())
    poor = sb.world({"bottle": 0, "tea": 0})
    cart = _by_id(sourcing_view(vb.place(poor, 2, "afternoon"), poor))["cart"]
    assert cart.takeable is False and _held(cart)["salt"] == (0, 0)


def test_taking_an_owed_remedy_warns() -> None:
    w = sb.world({"bottle": 0, "tea": 1})
    state = replace(vb.place(w, 2, "afternoon"), ledger=(Open("d_owe", 7, owes="tea", outcome="cured_a"),))
    tea = next(h for h in _by_id(sourcing_view(state, w))["cart"].holdings if h.id == "tea")
    assert (tea.held_now, tea.held_after) == (1, 0)
    assert [(o.villager.id, o.left_after) for o in tea.owed] == [("wilf", 0)]


def test_an_ingredient_wanted_is_shown_as_one() -> None:
    data = sb.content_data(sourcing=[sb.SOURCING[0], {**sb.SOURCING[1], "wants": ["tea", "root"]}])
    w = replace(W, content=content_from_data(data))
    state = replace(vb.place(w, 2, "afternoon"), stock=(("root", 1),))
    cart = _by_id(sourcing_view(state, w))["cart"]
    assert [(r.id, r.name, r.kind) for r in cart.wants] == [("tea", "Tea", "remedy"), ("root", "Root", "ingredient")]
    assert cart.takeable and _held(cart)["root"] == (1, 0)
    assert next(h for h in cart.holdings if h.id == "root").kind == "ingredient"


def test_a_bring_cut_by_the_cap_shows_what_comes_and_what_stays() -> None:
    w = sb.world(sourcing=[{**sb.SOURCING[0], "cap": 2}, *sb.SOURCING[1:]])
    state = vb.place(w, 1, "afternoon")
    bed = _by_id(sourcing_view(replace(state, stock=(*state.stock, ("root", 2), ("fern", 1))), w))["bed"]
    assert bed.cap == 2 and [(b.ingredient.id, b.count, b.clipped) for b in bed.brings] == [("root", 0, 1), ("fern", 1, 1)]
    assert _held(bed)["fern"] == (1, 2)
    whole = _by_id(sourcing_view(state, w))["bed"]
    assert [b.clipped for b in whole.brings] == [0, 0] and _by_id(sourcing_view(state, W))["bed"].cap is None
