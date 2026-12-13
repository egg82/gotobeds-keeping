"""The water mark (`engine/marsh/hold.py`; docs/decisions/marsh.md, "Workings stick the water mark, week by week"): a
reading is stuck when the week before it held more workings than releasings, shows the number before when stuck and
moves by its month's step otherwise, and nothing carries from one week to the next. Expected numbers are worked by hand
from `build.py`'s calendar."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import Calendar, State, World, chalk, flips_next, hold_band, sticks_next
from tests.marsh_contract.build import calendar, on

CAL = calendar()
W = World(CAL)


def _shown(state: State, cal: Calendar = CAL) -> list[tuple[int, bool]]:
    mark = chalk(state, World(cal))
    assert mark is not None
    return [(r.inches, r.stuck) for r in mark.shown]


def test_before_the_first_reading_the_door_shows_the_four_readings_before_day_one() -> None:
    assert _shown(on(1)) == [(47, False), (48, False), (49, False), (50, False)]
    mark = chalk(on(5), W)
    assert mark is not None and [r.day for r in mark.shown] == [-22, -15, -8, -1] and mark.weeks_stuck == 0


def test_the_door_has_seen_a_reading_of_its_own_only_once_a_saturday_after_day_one_is_chalked() -> None:
    def seen(day: int) -> bool:
        mark = chalk(on(day), W)
        assert mark is not None
        return mark.seen

    assert [(d, seen(d)) for d in (1, 5, 6, 7, 13)] == [(1, False), (5, False), (6, True), (7, True), (13, True)]


def test_with_no_workings_each_reading_moves_by_its_months_step() -> None:
    assert _shown(on(13)) == [(49, False), (50, False), (52, False), (54, False)]
    assert _shown(on(34))[-1] == (61, False)  # four February readings, then 7 March


def test_a_keeping_sticks_the_next_reading_and_only_that_one() -> None:
    assert _shown(on(6, keepings=(3,))) == [(48, False), (49, False), (50, False), (50, True)]
    assert _shown(on(13, keepings=(3,))) == [(49, False), (50, False), (50, True), (52, False)]


def test_a_releasing_in_the_same_week_cancels_one_working() -> None:
    assert _shown(on(6, keepings=(3,), released=(4,)))[-1] == (52, False)
    assert _shown(on(6, keepings=(2, 3), released=(4,)))[-1] == (50, True)


def test_two_workings_in_one_week_stick_one_reading_and_carry_nothing() -> None:
    assert _shown(on(13, keepings=(2, 3))) == [(49, False), (50, False), (50, True), (52, False)]


def test_a_working_on_the_reading_days_night_counts_toward_the_next_reading() -> None:
    assert _shown(on(6, keepings=(6,)))[-1] == (52, False)
    assert _shown(on(13, keepings=(6,)))[-1] == (52, True)
    assert _shown(on(6, keepings=(3,), released=(6,)))[-1] == (50, True)


def test_weeks_stuck_counts_stuck_readings_in_a_row_and_bands_from_four() -> None:
    weekly = (1, 8, 15, 22, 29)
    for day, weeks, band in [(5, 0, "moving"), (6, 1, "one"), (13, 2, "two"), (20, 3, "three"), (27, 4, "four"),
                             (34, 5, "four")]:
        mark = chalk(on(day, keepings=weekly), W)
        assert mark is not None and mark.weeks_stuck == weeks, day
        assert hold_band(on(day, keepings=weekly), W, "stuck") == band
    assert _shown(on(34, keepings=weekly)) == [(50, True)] * 4
    gap = chalk(on(20, keepings=(1, 15)), W)
    assert gap is not None and gap.weeks_stuck == 1


@pytest.mark.parametrize(("day", "keepings", "stuck", "longest"), [
    (5, (1, 8), "moving", "moving"), (6, (1, 8), "one", "one"), (13, (1, 8), "two", "two"),
    (34, (1, 8), "moving", "two"), (27, (1, 8, 22), "one", "two"), (34, (1, 15, 29), "one", "one"),
    (34, (1, 15, 22, 29), "three", "three"),
])
def test_the_longest_stuck_run_of_the_year_keeps_its_band_after_the_mark_moves_on(
        day: int, keepings: tuple[int, ...], stuck: str, longest: str) -> None:
    state = on(day, keepings=keepings)
    assert (hold_band(state, W, "stuck"), hold_band(state, W, "longest_stuck")) == (stuck, longest)


@pytest.mark.parametrize(("state", "working", "expected"), [
    (on(2), 1, True), (on(2), -1, False),
    (on(2, keepings=(1,)), -1, False), (on(2, keepings=(1,)), 1, True),
    (on(2, keepings=(1, 2)), -1, True),
    (on(6, keepings=(3,)), -1, False), (on(6, keepings=(3,)), 1, True),
])
def test_the_preview_says_whether_tonights_work_leaves_the_next_reading_stuck(state: State, working: int,
                                                                               expected: bool) -> None:
    assert sticks_next(state, W, working) is expected


@pytest.mark.parametrize("working", [1, -1])
@pytest.mark.parametrize("before", [(), (2,), (1, 2)])
def test_what_the_preview_says_is_what_the_next_reading_shows(before: tuple[int, ...], working: int) -> None:
    tonight = on(3, keepings=before)
    after = on(3, keepings=(*before, 3)) if working == 1 else on(3, keepings=before, released=(3,))
    mark = chalk(replace(after, day=6), W)
    assert mark is not None and mark.shown[-1].stuck is sticks_next(tonight, W, working)


@pytest.mark.parametrize(("state", "working", "expected"), [
    (on(2, keepings=(1,)), -1, True), (on(2, keepings=(1,)), 1, False),
    (on(2), -1, False), (on(2, keepings=(1, 2)), -1, False), (on(2, keepings=(1,), released=(2,)), -1, False),
])
def test_a_working_that_turns_a_still_week_to_moving_is_flagged(state: State, working: int, expected: bool) -> None:
    assert flips_next(state, W, working) is expected


def test_with_no_water_nothing_is_chalked_or_previewed() -> None:
    bare = World(Calendar(CAL.first_day, events=CAL.events))
    assert chalk(on(13, keepings=(3,)), bare) is None
    assert sticks_next(on(3), bare, 1) is None
    assert flips_next(on(3), bare, -1) is False
    assert hold_band(on(13, keepings=(3,)), bare, "stuck") == "moving"


def test_a_forgetting_sticks_the_mark_as_a_keeping_does() -> None:
    assert _shown(on(6, forgot=(3,)))[-1] == (50, True)
    assert _shown(on(6, forgot=(3,), released=(4,)))[-1] == (52, False)


def test_a_morning_slept_without_a_releasing_loosens_nothing() -> None:
    stayed_up = replace(on(6, keepings=(3,)), slept=(5,))
    assert _shown(stayed_up)[-1] == (50, True)


@pytest.mark.parametrize(("day", "keepings", "crowd"), [
    (13, (), ("waiting",) * 3),            # the mark moved on Saturday 13: a knot waits at the door
    (14, (10,), ("passing",)),             # it stuck: one walks past
    (21, (10, 17), ()),                    # stuck again: nobody is there
    (28, (10, 17, 24), ()),
])
def test_who_stands_at_the_door_thins_as_the_mark_sticks(day: int, keepings: tuple[int, ...], crowd: tuple[str, ...]) -> None:
    mark = chalk(on(day, keepings), W)
    assert mark is not None and mark.crowd == crowd


@pytest.mark.parametrize(("day", "band"), [(1, "none"), (6, "one"), (13, "two"), (20, "many"), (34, "many")])
def test_the_chalked_band_counts_saturdays_since_day_one_not_the_readings_before_it(day: int, band: str) -> None:
    assert hold_band(on(day), W, "chalked") == band
