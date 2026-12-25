"""Setting a remedy aside for a promise, and the villager calling back for it (`engine/counter/aside.py`): `SetAside`
from the shelf, `Make(recipe, aside)`, the return scene placed first in the next front-room slot, any beat of the
villager's handing it over, and a commission with a remedy set aside never lapsing. Fixtures: `stocked.py`."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (EndSlot, Make, Next, Refused, Serve, SetAside, Slot, WaitFor, apply, calls_back, counter,
                                 from_wire, preview_end_slot, to_wire)

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s

CURED = Serve("d_three", "c1", "r1")  # cured_a: owes tea
WORSE = Serve("d_three", "c1", "r2")  # worse_a: owes brine, which nothing holds


def owed(played: tuple[tuple[int, dict[str, list[str]]], ...] = ((1, b.day_of(["d_three"], ["s_one"])),), tea: int = 9):
    w = s.world(played, tea=tea)
    return w, b.owing(b.start(w), w, CURED, "tea")


def test_setting_one_aside_takes_it_from_stock_marks_the_commission_and_costs_nothing() -> None:
    w, state = owed()
    after = apply(state, SetAside("d_three"), w)
    assert after.held("tea") == state.held("tea") - 1 and after.hours_left == state.hours_left
    assert [(o.visit, o.set_aside) for o in after.ledger] == [("d_three", True)]


@pytest.mark.parametrize(("command", "reason"), [
    (SetAside("nobody"), "not_owed"), (SetAside("d_one"), "not_owed"),
])
def test_set_aside_is_refused_for_what_is_not_owed(command: SetAside, reason: str) -> None:
    w, state = owed()
    with pytest.raises(Refused) as refused:
        apply(state, command, w)
    assert refused.value.reason == reason


def test_set_aside_twice_or_with_none_held_is_refused() -> None:
    w, state = owed()
    with pytest.raises(Refused, match="already_set_aside"):
        apply(apply(state, SetAside("d_three"), w), SetAside("d_three"), w)
    w0, empty = owed(tea=0)
    with pytest.raises(Refused, match="not_in_stock"):
        apply(empty, SetAside("d_three"), w0)


def test_making_for_a_commission_sets_the_remedy_made_aside_and_leaves_the_shelf_as_it_was() -> None:
    w, state = owed(tea=0)
    noon = apply(state, EndSlot(), w)  # brew is known from day 1's afternoon
    made = apply(noon, Make("brew", "d_three"), w)
    assert made.held("tea") == 0 and [o.set_aside for o in made.ledger] == [True]
    assert apply(noon, Make("brew"), w).held("tea") == 1


def test_making_for_a_commission_owed_another_remedy_is_refused_and_changes_nothing() -> None:
    w = s.world(((1, b.day_of(["d_three"], ["s_one"])),), tea=0)
    noon = apply(apply(b.start(w), WORSE, w), EndSlot(), w)  # owes brine; brew makes tea
    with pytest.raises(Refused, match="not_owed"):
        apply(noon, Make("brew", "d_three"), w)


def test_the_wire_form_of_a_make_names_its_aside_only_when_it_has_one() -> None:
    assert to_wire(Make("brew")) == ("make", {"recipe": "brew"})
    assert to_wire(Make("brew", "d_three")) == ("make", {"recipe": "brew", "aside": "d_three"})
    assert from_wire(*to_wire(Make("brew", "d_three"))) == Make("brew", "d_three")
    assert from_wire(*to_wire(SetAside("d_three"))) == SetAside("d_three")
    with pytest.raises(Refused, match="bad_payload"):
        from_wire("make", {"recipe": "brew", "aside": 3})


def test_the_return_comes_first_in_the_next_front_room_slot_and_going_hands_the_remedy_over() -> None:
    w, state = owed()
    aside = apply(state, SetAside("d_three"), w)
    assert calls_back(aside, w, "d_three") == (1, Slot.AFTERNOON)
    noon = apply(aside, EndSlot(), w)
    assert counter(noon, w) == "r_d_three" and calls_back(noon, w, "d_three") == (1, Slot.AFTERNOON)
    taken = apply(noon, Next(), w)
    assert dict(taken.results)["d_three"] == "cured_a" and ("r_d_three", "seen") in taken.results
    assert taken.ledger == () and taken.held("tea") == aside.held("tea") and counter(taken, w) == "s_one"


def test_set_aside_in_the_afternoon_the_return_comes_next_morning_never_at_night() -> None:
    w, state = owed(((1, b.day_of(["d_three"], [], ["s_two"])),))
    aside = apply(apply(state, EndSlot(), w), SetAside("d_three"), w)
    assert calls_back(aside, w, "d_three") == (2, Slot.MORNING)
    night = apply(aside, EndSlot(), w)
    assert night.slot is Slot.NIGHT and counter(night, w) == "s_two"  # Wilf at night takes it: any beat of his does
    assert apply(night, Next(), w).ledger == ()
    morning = apply(replace(night, next_up=(), beat=1), EndSlot(), w)
    assert (morning.day, morning.slot, counter(morning, w)) == (2, Slot.MORNING, "r_d_three")


def test_a_morning_slept_through_puts_the_return_in_the_afternoon() -> None:
    w, state = owed()
    night = replace(apply(state, SetAside("d_three"), w), slot=Slot.NIGHT, beat=0, slept=(2,))
    assert calls_back(night, w, "d_three") == (2, Slot.AFTERNOON)
    after = apply(night, EndSlot(), w)
    assert (after.day, after.slot, counter(after, w)) == (2, Slot.AFTERNOON, "r_d_three")


def test_any_beat_of_the_villagers_going_hands_it_over_and_the_return_then_does_not_come() -> None:
    w, state = owed()
    aside = apply(state, SetAside("d_three"), w)
    noon = apply(apply(aside, EndSlot(), w), Next(), w)  # the return goes first
    assert noon.ledger == ()
    w2, state2 = owed(((1, b.day_of(["d_three", "s_one"], ["s_two"])),))
    aside2 = apply(state2, SetAside("d_three"), w2)
    assert counter(aside2, w2) == "s_one"  # Wilf's own scene, still this morning
    went = apply(aside2, Next(), w2)
    assert went.ledger == () and dict(went.results)["d_three"] == "cured_a"
    assert counter(apply(went, EndSlot(), w2), w2) == "s_two"


def test_a_commission_with_a_remedy_set_aside_never_lapses() -> None:
    w, state = owed()
    aside = apply(state, SetAside("d_three"), w)
    late = replace(aside, day=9, slot=Slot.NIGHT, beat=0)  # long past its due day 4
    morning = apply(late, EndSlot(), w)
    assert ("d_three", "none") not in morning.results and counter(morning, w) == "r_d_three"


def test_ending_the_slot_with_the_return_ahead_previews_the_remedy_taken() -> None:
    w, state = owed()
    noon = apply(apply(state, SetAside("d_three"), w), EndSlot(), w)
    [ahead] = [a for a in preview_end_slot(noon, w).ahead if a.beat == "r_d_three"]
    assert ahead.takes == ("d_three",) and ahead.effect == "unseen"
    assert dict(apply(noon, EndSlot(), w).results)["d_three"] == "cured_a"


def test_a_wait_past_the_slot_the_villager_calls_back_in_is_refused() -> None:
    w, state = owed(((1, b.day_of(["d_three"])), (9, b.day_of(["s_one"]))))
    aside = apply(apply(state, EndSlot(), w), SetAside("d_three"), w)  # calls back on day 2's morning
    with pytest.raises(Refused, match="played_day_between"):
        apply(aside, WaitFor("fri"), w)


def test_with_the_villagers_own_scene_at_the_counter_the_call_back_is_now() -> None:
    w, state = owed(((1, b.day_of(["d_three", "s_one"], ["s_two"])),))
    aside = apply(state, SetAside("d_three"), w)
    assert counter(aside, w) == "s_one"
    assert calls_back(aside, w, "d_three") == (1, Slot.MORNING)
    assert apply(aside, Next(), w).ledger == ()


def test_a_visit_of_theirs_at_the_counter_or_a_scene_at_night_leaves_the_call_back_at_the_next_front_room() -> None:
    w, state = owed(((1, b.day_of(["d_three", "d_free"])),))
    aside = apply(state, SetAside("d_three"), w)
    assert counter(aside, w) == "d_free" and calls_back(aside, w, "d_three") == (1, Slot.AFTERNOON)
    assert [o.set_aside for o in apply(aside, Serve("d_free", "c1", "r1"), w).ledger if o.visit == "d_three"] == [True]
    w2, state2 = owed(((1, b.day_of(["d_three"], [], ["s_two"])),))
    night = apply(apply(apply(state2, EndSlot(), w2), SetAside("d_three"), w2), EndSlot(), w2)
    assert counter(night, w2) == "s_two" and calls_back(night, w2, "d_three") == (2, Slot.MORNING)
