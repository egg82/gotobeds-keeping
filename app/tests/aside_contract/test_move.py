"""Moving a set-aside unit between two promises for the same remedy (`engine/counter/aside.py`, `MoveAside`): the unit is
re-pointed, never taken or returned to the shelf; the promise left without one is owed again; and each refusal changes
nothing. Fixtures: `stocked.py`."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import EndSlot, MoveAside, Open, Refused, Serve, SetAside, Slot, apply, calls_back, counter, from_wire, to_wire

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s


def two_owed(first_aside: bool = True, second_owes: str = "tea"):
    """Wilf's `d_three` and `d_one` both owe tea, the first with one set aside unless `first_aside` is False."""
    w = s.world(((1, b.day_of(["d_three"], ["d_one", "d_two"])),))
    state = b.owing(b.start(w), w, Serve("d_three", "c1", "r1"), "tea")
    state = replace(state, ledger=(*state.ledger, Open("d_one", 4, owes=second_owes, outcome="cured_a")))
    return w, apply(state, SetAside("d_three"), w) if first_aside else state


def test_a_move_re_points_the_unit_and_leaves_the_shelf_and_the_hours_alone() -> None:
    w, state = two_owed()
    after = apply(state, MoveAside("d_one", "d_three"), w)
    assert [(o.visit, o.set_aside) for o in after.ledger] == [("d_three", False), ("d_one", True)]
    assert after.stock == state.stock and after.hours_left == state.hours_left


def test_the_promise_left_without_a_unit_is_owed_again_and_neither_lapses_nor_echoes() -> None:
    w, state = two_owed()
    after = apply(state, MoveAside("d_one", "d_three"), w)
    assert after.results == state.results
    again = apply(after, SetAside("d_three"), w)
    assert [o.set_aside for o in again.ledger] == [True, True]


@pytest.mark.parametrize(("command", "reason"), [
    (MoveAside("nobody", "d_three"), "not_owed"), (MoveAside("d_one", "nobody"), "not_owed"),
    (MoveAside("d_two", "d_three"), "not_owed"),
    (MoveAside("d_three", "d_one"), "already_set_aside"), (MoveAside("d_one", "d_one"), "nothing_set_aside"),
])
def test_a_move_is_refused_and_changes_nothing(command: MoveAside, reason: str) -> None:
    w, state = two_owed()
    with pytest.raises(Refused) as refused:
        apply(state, command, w)
    assert refused.value.reason == reason


def test_a_move_between_two_promises_for_different_remedies_is_refused() -> None:
    w, state = two_owed(second_owes="brine")
    with pytest.raises(Refused, match="not_same_remedy"):
        apply(state, MoveAside("d_one", "d_three"), w)


def test_a_move_from_a_promise_holding_none_is_refused() -> None:
    w, state = two_owed(first_aside=False)
    with pytest.raises(Refused, match="nothing_set_aside"):
        apply(state, MoveAside("d_one", "d_three"), w)


def test_the_call_back_follows_the_unit() -> None:
    w, state = two_owed()
    moved = apply(state, MoveAside("d_one", "d_three"), w)
    assert calls_back(moved, w, "d_one") == (1, Slot.AFTERNOON)
    noon = apply(moved, EndSlot(), w)
    assert counter(noon, w) == "r_d_one"
    queued = apply(apply(state, EndSlot(), w), MoveAside("d_one", "d_three"), w)
    assert queued.next_up == ("r_d_one",)


def test_the_wire_form_names_both_promises() -> None:
    assert to_wire(MoveAside("d_one", "d_three")) == ("move_aside", {"visit": "d_one", "source": "d_three"})
    assert from_wire(*to_wire(MoveAside("d_one", "d_three"))) == MoveAside("d_one", "d_three")
    with pytest.raises(Refused, match="bad_payload"):
        from_wire("move_aside", {"visit": "d_one"})
