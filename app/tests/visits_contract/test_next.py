"""Next: the beat at the counter goes without the player acting, per beat kind. It costs no hours."""

from gotobeds_app.engine import Next, Open, State, WaitFor, World, apply, counter

from tests.visits_contract import build as b


def after_next(w: World, beat: str) -> tuple[State, State]:
    """The state before and after `Next` with `beat` at the counter (earlier beats of the morning gone first)."""
    before = b.to_counter(b.start(w), w, beat)
    return before, apply(before, Next(), w)


def test_the_due_is_counted_from_the_day_it_is_met_on_not_from_day_one() -> None:
    w = b.world([(3, b.day_of([], ["d_alt"]))])
    state = b.start(w)
    assert (state.day, state.slot.value) == (3, "afternoon")
    after = apply(state, Next(), w)
    assert after.ledger == (Open("d_alt", 3 + b.DUE_IN["d_alt"]),)


def test_next_puts_the_beat_behind_and_costs_no_hours() -> None:
    w = b.standard()
    before, after = after_next(w, "t_one")
    assert (after.beat, after.slot, after.day, after.hours_left) == (before.beat + 1, before.slot, before.day,
                                                                      before.hours_left)
    assert after.turn == before.turn + 1
    assert after.draws == before.draws and after.seed == before.seed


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
