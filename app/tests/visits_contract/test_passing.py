"""What passes on its own: an empty slot is never entered, and a scene whose `when` does not hold never comes."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import (
    EndSlot, Next, Open, Serve, Slot, Trade, WaitFor, World, apply, content_from_data, counter, preview_end_slot, slot_done,
)

from tests.visits_contract import build as b
from tests.visits_contract import stocked as s


def when_world(played: list[tuple[int, dict[str, list[str]]]], beat: str, states: list[str]) -> World:
    """The visits world with `s_two` coming only while `beat` stands in one of `states`."""
    data: dict[str, Any] = b.content_data(played)
    for scene in data["scenes"]:
        if scene["id"] == "s_two":
            scene["when"] = {"beat": beat, "is": states}
    return World(b.calendar(), content_from_data(data), b.cases())


def test_ending_a_slot_passes_the_empty_ones_after_it_and_the_preview_says_where_it_lands() -> None:
    w = b.world([(1, b.day_of(["s_one"], [], ["s_two"]))])
    preview = preview_end_slot(b.start(w), w)
    assert (preview.next_slot, preview.arrives.day, preview.skipped) == (Slot.NIGHT, 1, ())
    after = apply(b.start(w), EndSlot(), w)
    assert (after.day, after.slot, counter(after, w)) == (1, Slot.NIGHT, "s_two")


def test_a_new_game_starts_at_the_first_slot_with_something_in_it() -> None:
    w = b.world([(1, b.day_of([], ["s_one"]))])
    state = b.start(w)
    assert (state.day, state.slot, state.turn, counter(state, w)) == (1, Slot.AFTERNOON, 0, "s_one")


def test_something_owed_to_make_or_hand_over_keeps_a_slot_and_making_ahead_does_not() -> None:
    w = s.world(((1, b.day_of(["s_one"])), (5, b.day_of(["s_two"]))))
    ahead = apply(b.start(w), EndSlot(), w)  # brew can be made, but nothing is owed its tea
    assert (ahead.day, ahead.slot, counter(ahead, w)) == (5, Slot.MORNING, "s_two")
    held = s.world(((1, b.day_of(["d_three"])), (5, b.day_of(["s_two"]))), salt=0)
    served = apply(b.start(held), Serve("d_three", "c1", "r1"), held)  # owes tea, and nine are held
    assert apply(served, EndSlot(), held).slot is Slot.AFTERNOON
    unmade = s.world(((1, b.day_of(["d_three"])), (5, b.day_of(["s_two"]))), tea=0)
    owed = apply(b.start(unmade), Serve("d_three", "c1", "r1"), unmade)  # owes tea, none held, and brew makes it
    assert apply(owed, EndSlot(), unmade).slot is Slot.AFTERNOON


def test_a_held_remedy_holds_the_slot_only_while_no_return_of_its_villager_is_to_come() -> None:
    back = s.world(((1, b.day_of(["d_three"], ["s_one"])), (9, b.day_of(["s_two"]))))  # Wilf comes back in the afternoon
    served = apply(b.start(back), Serve("d_three", "c1", "r1"), back)  # owes tea, and nine are held
    assert counter(served, back) is None and slot_done(served, back), "the return hands it over: the morning is done"
    gone = s.world(((1, b.day_of(["d_three", "s_one"])), (9, b.day_of(["s_two"]))))  # his scene is this morning's
    came = apply(apply(b.start(gone), Serve("d_three", "c1", "r1"), gone), Next(), gone)
    assert counter(came, gone) is None and not slot_done(came, gone), "his return already came: the tea holds the slot"
    late = s.world(((1, b.day_of(["d_three"])), (9, b.day_of(["s_one"]))))  # he comes again only after the due day
    assert not slot_done(apply(b.start(late), Serve("d_three", "c1", "r1"), late), late)


def test_an_open_commission_keeps_the_slots_and_a_morning_with_one_is_entered() -> None:
    w = b.world([(1, b.day_of(["d_three"])), (9, b.day_of(["s_one"]))])
    opened = apply(b.start(w), Next(), w)
    assert opened.ledger == (Open("d_three", 4),)
    assert apply(opened, EndSlot(), w).slot is Slot.AFTERNOON
    night = replace(b.place(w, 1, "night"), ledger=(Open("d_three", 4, "tea", "cured_a"),))  # owed, nothing to hand over
    morning = apply(night, EndSlot(), w)
    assert (morning.day, morning.slot, counter(morning, w)) == (2, Slot.MORNING, None)


def test_past_the_last_played_day_an_empty_slot_is_entered() -> None:
    w = b.world([(1, b.day_of(["s_one"]))])
    after = apply(b.start(w), EndSlot(), w)
    assert (after.day, after.slot, counter(after, w)) == (2, Slot.MORNING, None)
    assert apply(after, EndSlot(), w).slot is Slot.AFTERNOON


def test_a_scene_comes_only_while_its_when_holds_judged_as_the_beats_go() -> None:
    w = when_world([(1, b.day_of(["t_one", "s_two", "s_one"]))], "t_one", ["traded"])
    traded = apply(b.start(w), Trade("t_one"), w)
    assert counter(traded, w) == "s_two"
    left = apply(b.start(w), Next(), w)
    assert counter(left, w) == "s_one"
    assert apply(left, Next(), w).results == (("t_one", "left"), ("s_one", "seen"))
    preview = preview_end_slot(b.start(w), w)
    assert [a.beat for a in preview.ahead] == ["t_one", "s_one"]


def test_a_scene_keyed_on_a_commission_follows_it_from_open_to_owed_to_its_result() -> None:
    owed = when_world([(1, b.day_of(["d_three", "s_two"]))], "d_three", ["owed"])
    assert counter(apply(b.start(owed), Next(), owed), owed) is None  # open, not owed
    w = when_world([(1, b.day_of(["d_three", "s_two"]))], "d_three", ["cured_a"])
    assert counter(apply(b.start(w), Serve("d_three", "c1", "r1"), w), w) == "s_two"
    assert counter(apply(b.start(w), Serve("d_three", "c1", "r2"), w), w) is None


def test_a_wait_that_would_land_on_an_empty_morning_is_refused() -> None:
    w = b.world([(1, b.day_of(["s_one"])), (9, b.day_of(["s_two"]))])
    assert b.refusal(b.place(w, 1, "morning"), WaitFor("thu"), w) == "lands_empty"
    held = b.world([(1, b.day_of(["d_three"])), (9, b.day_of(["s_two"]))])
    assert apply(apply(b.start(held), Next(), held), WaitFor("wed"), held).day == 3
