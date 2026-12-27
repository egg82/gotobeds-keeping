"""Serve: commit a diagnosis for the visit at the counter or an open commission. Free; recorded; a fizzled
step changes nothing and may be retried. What an outcome owes: `make_contract/test_serve_owed.py`."""
import pytest

from gotobeds_app.engine import Next, Open, Serve, WaitFor, Wait, apply, counter

from tests.visits_contract import build as b


def test_serving_the_visit_at_the_counter_records_the_outcome_and_puts_the_beat_behind() -> None:
    w = b.standard()
    before = b.start(w)
    after = apply(before, Serve("d_three", "c1", "r1"), w)
    assert after.results == (("d_three", "cured_a"),)
    assert (after.beat, counter(after, w)) == (1, "s_one")
    assert after.ledger == ()
    assert after.turn == before.turn + 1


def test_serving_is_free() -> None:
    w = b.standard()
    before = apply(b.start(w), Wait(2), w)
    after = apply(before, Serve("d_three", "c1", "r1"), w)
    assert (after.hours_left, after.slot, after.day) == (before.hours_left, before.slot, before.day)


def test_serving_in_a_closed_slot_works() -> None:
    w = b.world([(3, b.day_of(["d_alt"]))])
    closed = b.start(w)
    assert (closed.day, closed.hours_left) == (3, 0)
    assert apply(closed, Serve("d_alt", "c1", "r1"), w).results == (("d_alt", "cured_b"),)


@pytest.mark.parametrize("step,outcome", [(("c1", "r1"), "cured_a"), (("c1", "r2"), "worse_a"), (("c2", "r2"), "slept_a")])
def test_the_outcome_recorded_is_whatever_the_case_returns_cured_or_worsened(step: tuple[str, str], outcome: str) -> None:
    w = b.standard()
    assert apply(b.start(w), Serve("d_three", *step), w).results == (("d_three", outcome),)


def test_the_case_used_is_the_visits_case() -> None:
    w = b.world([(1, b.day_of(["d_alt", "d_three"]))])
    first = apply(b.start(w), Serve("d_alt", "c1", "r1"), w)
    assert first.results == (("d_alt", "cured_b"),)
    second = apply(first, Serve("d_three", "c1", "r1"), w)
    assert second.results == (("d_alt", "cured_b"), ("d_three", "cured_a"))
    assert b.calls(w, "case_b") == [("c1", "r1")] and b.calls(w, "case_a") == [("c1", "r1")]


def test_serving_a_commission_from_the_ledger_leaves_the_beat_where_it_is() -> None:
    w = b.standard()
    opened = apply(b.start(w), Next(), w)
    assert opened.ledger == (Open("d_three", 4),) and counter(opened, w) == "s_one"
    after = apply(opened, Serve("d_three", "c1", "r1"), w)
    assert after.ledger == ()
    assert after.results == (("d_three", "cured_a"),)
    assert (after.beat, counter(after, w)) == (opened.beat, "s_one")


def test_a_commission_can_be_served_through_the_end_of_its_due_day() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    state = b.to_slot(apply(b.start(w), Next(), w), w, 2, "night")
    assert state.ledger == (Open("d_one", 2),)
    assert apply(state, Serve("d_one", "c1", "r1"), w).results == (("d_one", "cured_a"),)


def test_serving_one_commission_keeps_the_others_in_order() -> None:
    w = b.world([(1, b.day_of(["d_three", "d_one", "d_two"]))])
    state = b.start(w)
    for _ in range(3):
        state = apply(state, Next(), w)
    after = apply(state, Serve("d_one", "c1", "r1"), w)
    assert after.ledger == (Open("d_three", 4), Open("d_two", 3))


def test_a_visit_at_the_counter_and_open_on_the_ledger_leaves_both() -> None:
    w = b.world([(1, b.day_of(["d_three"])), (2, b.day_of(["d_three"]))])
    state = apply(apply(b.start(w), Next(), w), WaitFor("tue"), w)
    assert counter(state, w) == "d_three" and state.ledger == (Open("d_three", 4),)
    after = apply(state, Serve("d_three", "c1", "r1"), w)
    assert (after.ledger, after.beat, counter(after, w)) == ((), 1, None)
    assert after.results == (("d_three", "cured_a"),)


@pytest.mark.parametrize("visit", ["d_free", "d_one", "nobody", "", "t_one", "s_one"])
def test_a_visit_that_is_not_at_the_counter_or_open_is_not_here(visit: str) -> None:
    w = b.standard()
    state = b.start(w)
    snapshot = repr(state)
    assert b.refusal(state, Serve(visit, "c1", "r1"), w) == "not_here"
    assert repr(state) == snapshot


def test_a_visit_already_left_or_served_is_not_here() -> None:
    w = b.standard()
    state = b.to_counter(b.start(w), w, "d_free")
    left = apply(state, Next(), w)
    assert b.refusal(left, Serve("d_free", "c1", "r1"), w) == "not_here"
    served = apply(b.start(w), Serve("d_three", "c1", "r1"), w)
    assert b.refusal(served, Serve("d_three", "c1", "r1"), w) == "not_here"


def test_a_fizzled_step_changes_nothing_and_may_be_retried() -> None:
    w = b.standard()
    state = b.start(w)
    assert b.refusal(state, Serve("d_three", "c2", "r1"), w) == "fizzled"
    assert state.results == () and state.beat == 0 and counter(state, w) == "d_three"
    retried = apply(state, Serve("d_three", "c1", "r1"), w)
    assert retried == apply(b.start(w), Serve("d_three", "c1", "r1"), w)
