"""The wall (story bible, Magic rules, "The worker pays"): a visit's ring is hung as the visit leaves the counter, due
on its date; a renewal tied before then changes nothing, and one tied on or after it makes the ring due a year on."""
from dataclasses import replace

from gotobeds_app.engine import Hung, Next, Serve, Thread, apply, is_due, new_game
from tests.back_room_contract.build import RING_DUE_DAY, world
from tests.visits_contract.build import calendar, to_slot

NEXT_YEAR = RING_DUE_DAY + 365
HELD = ("pat",)


def test_the_calendar_finds_the_next_day_on_a_date() -> None:
    cal = calendar()
    assert cal.next_on(1, 2, 5) == RING_DUE_DAY and cal.next_on(RING_DUE_DAY, 2, 5) == RING_DUE_DAY
    assert cal.next_on(RING_DUE_DAY + 1, 2, 5) == NEXT_YEAR and cal.next_on(1, 2, 2) == 1


def test_a_visits_ring_hangs_when_it_leaves_the_counter_by_any_way() -> None:
    w = world()
    start = new_game(1, w)
    assert start.wall == ()
    for command in (Next(), Serve("v_pat", "c1", "real")):
        assert apply(start, command, w).wall == (Hung("r", RING_DUE_DAY, HELD),)
    assert to_slot(start, w, 1, "afternoon").wall == (Hung("r", RING_DUE_DAY, HELD),)


def test_a_ring_is_tight_before_its_due_day_and_due_from_it() -> None:
    s = new_game(1, world())
    ring = Hung("r", RING_DUE_DAY, HELD)
    assert not is_due(replace(s, day=RING_DUE_DAY - 1), ring)
    assert is_due(replace(s, day=RING_DUE_DAY), ring) and is_due(replace(s, day=RING_DUE_DAY + 1), ring)


def test_a_renewal_before_the_ring_is_due_changes_nothing_on_the_wall() -> None:
    w = world()
    night = to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w, 1, "night")
    tied = apply(night, Thread("v_pat", ("a", "b", "c")), w)
    assert tied.wall == night.wall == (Hung("r", RING_DUE_DAY, HELD),) and tied.workings == ((tied.day, "keeping"),)


def test_a_renewal_on_or_after_the_due_day_makes_it_due_a_year_on() -> None:
    w = world()
    night = to_slot(apply(new_game(1, w), Serve("v_pat", "c1", "renew"), w), w, 1, "night")
    for day in (RING_DUE_DAY, RING_DUE_DAY + 1):
        tied = apply(replace(night, day=day), Thread("v_pat", ("a", "b", "c")), w)
        assert tied.wall == (Hung("r", NEXT_YEAR, HELD),)
