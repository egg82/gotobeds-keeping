"""Serve: commit a diagnosis for the visit at the counter or an open commission. Free; recorded; refusals in order;
a fizzled step changes nothing and may be retried."""
import pytest

from gotobeds_app.engine import EndSlot, Next, Open, Serve, WaitFor, Wait, apply, counter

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


def test_serving_with_no_hours_left_works() -> None:
    w = b.standard()
    state = apply(b.start(w), Wait(b.hours("morning")), w)
    assert apply(state, Serve("d_three", "c1", "r1"), w).results == (("d_three", "cured_a"),)


def test_serving_in_a_closed_slot_works() -> None:
    w = b.world([(3, b.day_of(["d_alt"]))])
    closed = apply(b.start(w), WaitFor("wed"), w)
    assert closed.hours_left == 0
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
    assert w.cases["case_b"].calls == [("c1", "r1")] and w.cases["case_a"].calls == [("c1", "r1")]


def test_a_visit_with_no_due_can_be_served_at_the_counter_and_never_touches_the_ledger() -> None:
    w = b.world([(1, b.day_of(["d_free"]))])
    after = apply(b.start(w), Serve("d_free", "c1", "r2"), w)
    assert (after.results, after.ledger) == ((("d_free", "worse_a"),), ())


def test_serving_a_commission_from_the_ledger_leaves_the_beat_where_it_is() -> None:
    w = b.standard()
    opened = apply(b.start(w), Next(), w)
    assert opened.ledger == (Open("d_three", 4),) and counter(opened, w) == "s_one"
    after = apply(opened, Serve("d_three", "c1", "r1"), w)
    assert after.ledger == ()
    assert after.results == (("d_three", "cured_a"),)
    assert (after.beat, counter(after, w)) == (opened.beat, "s_one")


def test_a_commission_can_be_served_on_a_later_day_with_nothing_at_the_counter() -> None:
    w = b.world([(1, b.day_of(["d_three"]))])
    state = b.passes(apply(b.start(w), Next(), w), w, 4)
    assert (state.day, counter(state, w)) == (2, None)
    after = apply(state, Serve("d_three", "c1", "r2"), w)
    assert (after.results, after.ledger, after.beat) == ((("d_three", "worse_a"),), (), 0)


def test_a_commission_can_be_served_through_the_end_of_its_due_day() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    state = b.to_slot(apply(b.start(w), Next(), w), w, 2, "night")
    assert state.ledger == (Open("d_one", 2),)
    assert apply(state, Serve("d_one", "c1", "r1"), w).results == (("d_one", "cured_a"),)


def test_a_commission_cannot_be_served_after_its_due_day() -> None:
    w = b.world([(1, b.day_of(["d_one"]))])
    state = b.to_slot(apply(b.start(w), Next(), w), w, 3, "morning")
    assert b.refusal(state, Serve("d_one", "c1", "r1"), w) == "not_here"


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


def test_a_trade_visit_or_scene_at_the_counter_cannot_be_served() -> None:
    w = b.standard()
    state = b.to_counter(b.start(w), w, "s_one")
    assert b.refusal(state, Serve("s_one", "c1", "r1"), w) == "not_here"
    state = b.to_counter(state, w, "t_one")
    assert b.refusal(state, Serve("t_one", "c1", "r1"), w) == "not_here"


def test_a_visit_already_left_or_served_is_not_here() -> None:
    w = b.standard()
    state = b.to_counter(b.start(w), w, "d_free")
    left = apply(state, Next(), w)
    assert b.refusal(left, Serve("d_free", "c1", "r1"), w) == "not_here"
    served = apply(b.start(w), Serve("d_three", "c1", "r1"), w)
    assert b.refusal(served, Serve("d_three", "c1", "r1"), w) == "not_here"


def test_a_commission_served_from_the_ledger_cannot_be_served_twice() -> None:
    w = b.standard()
    state = apply(apply(b.start(w), Next(), w), Serve("d_three", "c1", "r1"), w)
    assert b.refusal(state, Serve("d_three", "c1", "r1"), w) == "not_here"


def test_not_here_comes_before_the_cases_own_codes() -> None:
    w = b.standard()
    state = b.start(w)
    assert b.refusal(state, Serve("nobody", "zz", "zz"), w) == "not_here"
    assert b.refusal(state, Serve("d_free", "zz", "zz"), w) == "not_here"


@pytest.mark.parametrize("step,code", [(("zz", "r1"), "unknown_condition"), (("c1", "zz"), "unknown_remedy")])
def test_the_cases_own_code_for_a_bad_step_is_passed_on_and_nothing_changes(step: tuple[str, str], code: str) -> None:
    w = b.standard()
    state = b.start(w)
    snapshot = repr(state)
    assert b.refusal(state, Serve("d_three", *step), w) == code
    assert repr(state) == snapshot
    assert apply(state, Serve("d_three", "c1", "r1"), w).results == (("d_three", "cured_a"),)


def test_a_bad_step_on_a_commission_changes_nothing_either() -> None:
    w = b.standard()
    opened = apply(b.start(w), Next(), w)
    assert b.refusal(opened, Serve("d_three", "zz", "r1"), w) == "unknown_condition"
    assert opened.ledger == (Open("d_three", 4),)


def test_a_fizzled_step_changes_nothing_and_may_be_retried() -> None:
    w = b.standard()
    state = b.start(w)
    assert b.refusal(state, Serve("d_three", "c2", "r1"), w) == "fizzled"
    assert state.results == () and state.beat == 0 and counter(state, w) == "d_three"
    retried = apply(state, Serve("d_three", "c1", "r1"), w)
    assert retried == apply(b.start(w), Serve("d_three", "c1", "r1"), w)


def test_a_fizzled_step_on_a_commission_leaves_it_open_for_a_retry() -> None:
    w = b.standard()
    opened = apply(b.start(w), Next(), w)
    assert b.refusal(opened, Serve("d_three", "c1", "r3"), w) == "fizzled"
    assert opened.ledger == (Open("d_three", 4),)
    assert apply(opened, Serve("d_three", "c2", "r2"), w).results == (("d_three", "slept_a"),)


def test_serving_does_not_spend_the_slot_or_end_it() -> None:
    w = b.world([(1, b.day_of(["d_free", "d_three"]))])
    state = apply(b.start(w), Serve("d_free", "c1", "r1"), w)
    assert state.slot == b.start(w).slot and counter(state, w) == "d_three"
    assert apply(state, EndSlot(), w).ledger == (Open("d_three", 4),)
