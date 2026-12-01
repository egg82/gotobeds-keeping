"""A trade's remedies carry Ebba's label, and say which owed commissions handing one over would leave short."""
from dataclasses import replace

from gotobeds_app.api.counter_views import HoldingView, trade_view
from gotobeds_app.engine import Open, State, World, content_from_data

from tests.make_contract import build as mb
from tests.visits_contract import build as vb

OWED = Open("d_owe", due=3, owes="tea", outcome="cured_a")
OWED_B = Open("d_owe_b", due=3, owes="tea", outcome="cured_a")


def labelled(on_hand: dict[str, int] | None = None) -> World:
    data = mb.content_data(on_hand)
    next(r for r in data["remedies"] if r["id"] == "tea")["label"] = "For anyone who can't sleep."
    return World(vb.calendar(), content_from_data(data), vb.cases())


def holding(w: World, state: State, item: str) -> HoldingView:
    visit = next(v for v in w.content.visits if v.id == "t_a")
    return next(h for h in trade_view(state, w, visit).holdings if h.id == item)


def owing(w: World, *entries: Open) -> State:
    return replace(vb.to_counter(vb.start(w), w, "t_a"), ledger=entries)


def test_a_remedy_carries_its_label_and_the_rest_carry_none() -> None:
    w = labelled()
    state = owing(w)
    assert holding(w, state, "tea").label == "For anyone who can't sleep."
    assert [holding(w, state, i).label for i in ("tonic", "salt")] == [None, None]


def test_handing_over_the_last_one_names_who_is_owed_it() -> None:
    w = labelled()  # tea 1, the trade pays it
    owed = holding(w, owing(w, OWED), "tea").owed
    assert [(o.villager.id, o.left_after) for o in owed] == [("wilf", 0)]


def test_stock_that_still_covers_the_commission_warns_of_nothing() -> None:
    w = labelled({"tea": 2})
    assert holding(w, owing(w, OWED), "tea").owed == []


def test_only_the_commissions_the_stock_cannot_meet_are_named() -> None:
    w = labelled({"tea": 2})  # after the trade one is left: the first owed is covered, the second is not
    owed = holding(w, owing(w, OWED, OWED_B), "tea").owed
    assert [o.left_after for o in owed] == [1]


def test_a_remedy_the_trade_leaves_alone_warns_of_nothing() -> None:
    w = labelled({"tonic": 2})  # the trade takes the tonic, not the owed tea
    assert holding(w, owing(w, OWED), "tea").owed == []
