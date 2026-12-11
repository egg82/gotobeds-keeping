"""Every played week shows a mark (`sim/story/marks.py`): story weeks with no mark are counted per policy against a floor
that only tightens. The count goes red on a week emptied on purpose, the floor fails both ways, and a run records the
day each beat first reached the counter."""
from gotobeds_app.services import shipped
from gotobeds_app.sim.run import play
from gotobeds_app.sim.story.marks import Density, density_failures, empty_weeks, load_floor, mark_days, placed_days
from gotobeds_app.sim.violation import MARK_DENSITY

FORTNIGHT = list(range(1, 15))
"""Days 1 to 14: two ISO weeks, since day 1 is a Monday."""


def test_a_week_with_a_mark_in_it_is_not_empty() -> None:
    assert empty_weeks(shipped().calendar, FORTNIGHT, [3, 10], 284) == (2, 0)


def test_a_week_emptied_on_purpose_is_counted() -> None:
    assert empty_weeks(shipped().calendar, FORTNIGHT, [3], 284) == (2, 1)


def test_days_from_the_ending_day_on_are_not_counted() -> None:
    assert empty_weeks(shipped().calendar, FORTNIGHT, [3], 8) == (1, 0)


def test_the_floor_fails_over_it_under_it_and_without_it() -> None:
    floor = {"a": 3, "b": 3, "gone": 1}
    found = [Density("a", 1, 9, 4, 4), Density("b", 1, 9, 2, 2), Density("c", 1, 9, 0, 0)]
    details = [f.violation.detail for f in density_failures(found, floor)]
    assert all(f.violation.invariant == MARK_DENSITY for f in density_failures(found, floor))
    assert len(details) == 4
    assert "over its floor of 3" in details[0] and "lower the floor to 2" in details[1]
    assert "no floor" in details[2] and "gone" in details[3]
    assert density_failures([Density("a", 1, 9, 3, 3)], {"a": 3}) == []


def test_the_shipped_floor_names_every_policy() -> None:
    from gotobeds_app.sim.policies import load_policies
    assert load_floor().keys() == {p.name for p in load_policies()}


def test_a_run_records_the_day_each_beat_first_came() -> None:
    run = play(shipped(), 1, "obliging", 3, checked=False)
    assert run.readout.first_came["bryony_gran_tired"] == 1
    assert run.readout.first_came["josiah_cart"] == 2
    assert mark_days(run, frozenset({"josiah_cart"}), frozenset()) == [2]


def test_an_anchor_day_with_only_its_customer_is_not_a_story_day() -> None:
    placed = placed_days(shipped())
    played = {d.day for d in shipped().content.days.played}
    assert {58, 61} <= played and 58 in placed and 61 not in placed
