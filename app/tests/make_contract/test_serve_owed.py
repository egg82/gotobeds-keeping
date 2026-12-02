"""Serve with and without `hands_over`: the refusal order, the ledger, and the lapse of an owed commission."""
from gotobeds_app.engine import EndSlot, Open, Serve, State, World, apply

from tests.make_contract import build as mb
from tests.visits_contract import build as vb


def at(w: World, beat: str) -> State:
    return vb.to_counter(vb.start(w), w, beat)


def test_serve_without_hands_over_concludes_as_before() -> None:
    w = mb.world()
    before = at(w, "d_plain")
    after = apply(before, Serve("d_plain", "c1", "r1"), w)
    assert after.results[-1] == ("d_plain", "cured_a")
    assert after.stock == before.stock and "d_plain" not in mb.ids(after)


def test_serve_with_hands_over_leaves_the_visit_owed() -> None:
    w = mb.world()
    before = at(w, "d_owe")
    after = vb.owing(before, w, Serve("d_owe", "c1", "r1"), "draught")
    assert after.ledger == (Open("d_owe", before.day + 3, owes="draught", outcome="cured_a"),)  # first beat: nothing passed
    assert after.results == before.results
    assert after.stock == before.stock and after.turn == before.turn + 1


def test_an_outcome_without_hands_over_on_the_same_visit_concludes() -> None:
    w = mb.world()
    after = apply(at(w, "d_owe"), Serve("d_owe", "c1", "r2"), w)  # worse_a: nothing handed over
    assert after.results[-1] == ("d_owe", "worse_a") and mb.ids(after) == []


def test_owed_commissions_append_in_order_with_their_own_due_days() -> None:
    w = mb.world()
    state = at(w, "d_owe")
    state = vb.owing(state, w, Serve("d_owe", "c1", "r1"), "draught")
    state = vb.to_counter(state, w, "d_owe_b")
    state = apply(state, Serve("d_owe_b", "c1", "r1"), w)
    assert state.ledger == (Open("d_owe", 1 + 3, owes="draught", outcome="cured_a"),
                            Open("d_owe_b", 1 + 2, owes="tonic", outcome="cured_a"))


def test_serving_an_open_commission_replaces_it_and_keeps_its_due_day() -> None:
    w = mb.world()
    state = vb.to_slot(vb.start(w), w, 1, "afternoon")
    state = apply(state, EndSlot(), w)  # d_undiag goes unseen and becomes a commission
    (opened,) = [o for o in state.ledger if o.visit == "d_undiag"]
    assert opened.owes is None and opened.outcome is None
    state = vb.to_slot(state, w, 2, "morning")
    after = apply(state, Serve("d_undiag", "c2", "r2"), w)  # slept_a hands over draught
    assert [o for o in after.ledger if o.visit == "d_undiag"] == [
        Open("d_undiag", opened.due, owes="draught", outcome="slept_a")]
    assert ("d_undiag", "slept_a") not in after.results


def test_serving_an_open_commission_without_hands_over_concludes_it() -> None:
    w = mb.world()
    state = apply(vb.to_slot(vb.start(w), w, 1, "afternoon"), EndSlot(), w)
    after = apply(state, Serve("d_undiag", "c1", "r1"), w)
    assert "d_undiag" not in mb.ids(after) and after.results[-1] == ("d_undiag", "cured_a")


def test_not_here() -> None:
    w = mb.world()
    state = at(w, "d_owe")
    mb.refuses(state, Serve("d_undiag", "c1", "r1"), w, "not_here")  # a later slot's visit
    mb.refuses(state, Serve("nobody", "c1", "r1"), w, "not_here")


def test_already_owed_beats_the_case_codes() -> None:
    w = mb.world()
    state = vb.owing(at(w, "d_owe"), w, Serve("d_owe", "c1", "r1"), "draught")
    for step in (("c1", "r1"), ("zz", "r1"), ("c1", "zz"), ("c2", "r1")):
        mb.refuses(state, Serve("d_owe", *step), w, "already_owed")


def test_case_codes_then_fizzled_and_nothing_changes() -> None:
    w = mb.world()
    state = at(w, "d_owe")
    mb.refuses(state, Serve("d_owe", "zz", "r1"), w, "unknown_condition")
    mb.refuses(state, Serve("d_owe", "c1", "zz"), w, "unknown_remedy")
    mb.refuses(state, Serve("d_owe", "c2", "r1"), w, "fizzled")


def test_owed_commission_is_servable_to_the_end_of_its_due_day_then_lapses() -> None:
    w = mb.world()
    state = vb.owing(at(w, "d_owe"), w, Serve("d_owe", "c1", "r1"), "draught")  # due day 4
    state = vb.to_slot(state, w, 4, "night")
    assert "d_owe" in mb.ids(state) and ("d_owe", "none") not in state.results
    state = apply(state, EndSlot(), w)
    assert state.day == 5 and "d_owe" not in mb.ids(state)
    assert ("d_owe", "none") in state.results
    assert state.held("draught") == 2

