"""Next: the beat at the counter goes without the player acting, per beat kind. It costs no hours."""
import pytest

from gotobeds_app.engine import Next, Open, State, Wait, WaitFor, World, apply, counter

from tests.visits_contract import build as b


def after_next(w: World, beat: str) -> tuple[State, State]:
    """The state before and after `Next` with `beat` at the counter (earlier beats of the morning gone first)."""
    before = b.to_counter(b.start(w), w, beat)
    return before, apply(before, Next(), w)


@pytest.mark.parametrize("visit", ["d_three", "d_one", "d_two"])
def test_a_diagnosis_visit_with_a_due_opens_a_commission_due_in_days_after_today(visit: str) -> None:
    w = b.world([(1, b.day_of([visit]))])
    after = apply(b.start(w), Next(), w)
    assert after.ledger == (Open(visit, 1 + b.DUE_IN[visit]),)
    assert after.results == ()


def test_the_due_is_counted_from_the_day_it_is_met_on_not_from_day_one() -> None:
    w = b.world([(3, b.day_of([], ["d_alt"]))])
    state = b.to_slot(apply(b.start(w), WaitFor("wed"), w), w, 3, "afternoon")
    after = apply(state, Next(), w)
    assert after.ledger == (Open("d_alt", 3 + b.DUE_IN["d_alt"]),)


def test_a_diagnosis_visit_with_no_due_records_left_and_opens_nothing() -> None:
    w = b.world([(1, b.day_of(["d_free"]))])
    after = apply(b.start(w), Next(), w)
    assert after.results == (("d_free", "left"),)
    assert after.ledger == ()


def test_a_trade_visit_records_left() -> None:
    w = b.world([(1, b.day_of(["t_one"]))])
    after = apply(b.start(w), Next(), w)
    assert after.results == (("t_one", "left"),)
    assert after.ledger == ()


def test_a_scene_records_seen() -> None:
    w = b.world([(1, b.day_of(["s_one"]))])
    after = apply(b.start(w), Next(), w)
    assert after.results == (("s_one", "seen"),)
    assert after.ledger == ()


def test_next_puts_the_beat_behind_and_costs_no_hours() -> None:
    w = b.standard()
    before, after = after_next(w, "t_one")
    assert (after.beat, after.slot, after.day, after.hours_left) == (before.beat + 1, before.slot, before.day,
                                                                      before.hours_left)
    assert after.turn == before.turn + 1
    assert after.draws == before.draws and after.seed == before.seed


def test_next_costs_no_hours_when_some_are_already_spent() -> None:
    w = b.standard()
    state = apply(b.start(w), Wait(3), w)
    assert apply(state, Next(), w).hours_left == state.hours_left == b.hours("morning") - 3


def test_next_works_with_no_hours_left() -> None:
    w = b.standard()
    state = apply(b.start(w), Wait(b.hours("morning")), w)
    assert state.hours_left == 0
    assert counter(apply(state, Next(), w), w) == "s_one"


def test_next_works_in_a_closed_slot() -> None:
    w = b.standard()
    closed = apply(b.start(w), WaitFor("wed"), w)
    assert (closed.day, closed.hours_left) == (3, 0)
    assert counter(closed, w) == "t_two"
    after = apply(closed, Next(), w)
    assert (after.results, counter(after, w)) == (closed.results + (("t_two", "left"),), "d_alt")


def test_results_and_ledger_accumulate_in_the_order_the_beats_went() -> None:
    w = b.standard()
    state = b.start(w)
    for _ in range(4):
        state = apply(state, Next(), w)
    assert state.ledger == (Open("d_three", 4),)
    assert state.results == (("s_one", "seen"), ("t_one", "left"), ("d_free", "left"))


def test_two_commissions_stay_on_the_ledger_in_the_order_opened() -> None:
    w = b.world([(1, b.day_of(["d_two", "d_one", "d_three"]))])
    state = b.start(w)
    for _ in range(3):
        state = apply(state, Next(), w)
    assert state.ledger == (Open("d_two", 3), Open("d_one", 2), Open("d_three", 4))


def test_next_with_an_empty_counter_is_nothing_here_and_changes_nothing() -> None:
    w = b.standard()
    state = b.to_slot(b.start(w), w, 2, "morning")
    snapshot = repr(state)
    assert b.refusal(state, Next(), w) == "nothing_here"
    assert repr(state) == snapshot


def test_next_after_the_last_beat_is_nothing_here() -> None:
    w = b.world([(1, b.day_of(["s_one"]))])
    done = apply(b.start(w), Next(), w)
    assert b.refusal(done, Next(), w) == "nothing_here"


def test_next_in_a_slot_with_no_beats_of_a_played_day_is_nothing_here() -> None:
    w = b.world([(1, b.day_of(["s_one"]))])
    afternoon = b.to_slot(b.start(w), w, 1, "afternoon")
    assert b.refusal(afternoon, Next(), w) == "nothing_here"


def test_next_never_reads_the_cases() -> None:
    w = b.standard()
    state = b.start(w)
    for _ in range(4):
        state = apply(state, Next(), w)
    assert all(b.calls(w, name) == [] for name in w.cases)
