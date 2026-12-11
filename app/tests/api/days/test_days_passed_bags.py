"""Cobb's and the chalk's facts in the shop's line for days passed are each a bag of wordings, one picked by the week the
fact fell in (`bagged` in `api/views/days/passed.py`): stable for a save and a day, every wording heard over a year, each
one reading right after every opener, and a pass of one day that carries one is never called quiet."""
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.api.views.days.passed import WEEK, bagged, days_passed_line
from gotobeds_app.engine.content.kinds.days_passed import DaysPassed, EventLines
from tests.api.days.test_days_passed import MET, NAMED, PASSED, START, WORKED, WORLD, at, count, frag, later, said, sentence

BAGGED = ("chalk", "cobb")
YEAR = range(1, 366)
BOTH = replace(START, workings=((2, "keeping"), (3, "keeping"), (9, "keeping"), (10, "keeping")))

CASES = {
    ("chalk", "moved"): (range(5, 7), START),
    ("chalk", "moved_every"): (range(5, 14), START),
    ("chalk", "named"): (range(12, 15), NAMED),
    ("chalk", "still"): (range(12, 15), WORKED),
    ("chalk", "still_every"): (range(5, 15), BOTH),
    ("chalk", "still_then_moved"): (range(12, 22), WORKED),
    ("chalk", "mixed"): (range(5, 15), WORKED),
    ("cobb", "idle"): (range(4, 5), START),
    ("cobb", "idle_every"): (range(4, 12), START),
}
"""Each bag's case, with days and a state that call for it."""
FILLS = {"chalk": {"weekday": "Saturday"}, "cobb": {"weekday": "Thursday"}}


def event(name: str, passed: DaysPassed = PASSED) -> EventLines:
    return next(e for e in passed.events if e.event == name)


def thin_or_unused(passed: DaysPassed) -> list[tuple[str, str, str]]:
    """Each bagged case with fewer than 3 wordings, or a wording no week of the year picks."""
    found: list[tuple[str, str, str]] = []
    for name in BAGGED:
        e = event(name, passed)
        for case, bag in e.lines.items():
            used = {bagged(START, e, case, d) for d in YEAR}
            if len(bag) < 3:
                found.append((name, case, "thin"))
            elif used != set(bag):
                found.append((name, case, "unused"))
    return found


def test_each_bagged_fact_has_three_or_four_wordings_and_the_year_uses_every_one() -> None:
    assert thin_or_unused(PASSED) == []
    assert {(n, c) for n in BAGGED for c in event(n).lines} == set(CASES)
    assert all(3 <= len(bag) <= 4 for n in BAGGED for bag in event(n).lines.values())


def test_a_one_wording_bag_is_found() -> None:
    chalk = event("chalk")
    planted = replace(chalk, lines={**chalk.lines, "moved": chalk.lines["moved"][:1]})
    thin = replace(PASSED, events=tuple(planted if e.event == "chalk" else e for e in PASSED.events))
    assert thin_or_unused(thin) == [("chalk", "moved", "thin")]


def test_the_wording_is_a_shuffle_bag_over_consecutive_weeks() -> None:
    e = event("chalk")
    bag = e.lines["still"]
    for start in (0, 4, 16):  # blocks run in the bag's length
        week = [bagged(START, e, "still", (start + i) * WEEK + 6) for i in range(len(bag))]
        assert sorted(week) == sorted(bag)


def test_the_pick_is_stable_for_a_save_and_a_day_and_differs_across_saves() -> None:
    first = [said(range(d, d + 1), met=MET) for d in range(4, 100, 7)]
    assert first == [said(range(d, d + 1), met=MET) for d in range(4, 100, 7)]
    assert len(set(first)) > 3
    other = engine.new_game(2, WORLD)
    assert [bagged(START, event("cobb"), "idle", d) for d in range(4, 200, 7)] != [
        bagged(other, event("cobb"), "idle", d) for d in range(4, 200, 7)]


def test_the_composed_line_says_each_wording_over_the_year() -> None:
    texts = [said(range(d, d + 1)) for d in range(6, 366, 7)]
    heard = {w for w in event("chalk").lines["moved"] if any(t.endswith(sentence(frag(w, weekday="Saturday"))) for t in texts)}
    assert heard == set(event("chalk").lines["moved"])


def planted_world(name: str, case: str, line: str) -> engine.World:
    e = event(name)
    one = replace(e, lines={**e.lines, case: (line,)})
    return replace(WORLD, content=replace(WORLD.content, days_passed=replace(
        PASSED, events=tuple(one if x.event == name else x for x in PASSED.events))))


def said_in(world: engine.World, days: range, state: engine.State, later_by: int, met: tuple[str, ...]) -> str:
    after = replace(state, day=days.stop, met=met)
    line = days_passed_line(after, world, [engine.day_facts(after, world, d) for d in days], later_by)
    assert line is not None
    return line.spans[0].text


def test_every_wording_reads_right_after_every_opener() -> None:
    for (name, case), (days, state) in CASES.items():
        for member in event(name).lines[case]:
            world = planted_world(name, case, member)
            for n in (1, 2, 3, 4):
                text = said_in(world, days, state, n, MET if name == "cobb" else ())
                head = count("day") if n == 1 else count("days", n)
                assert text.startswith(sentence(head)), (member, n, text)
                said_last = frag(member, **FILLS[name])
                assert text.endswith(f"{said_last}.") or text.endswith(sentence(said_last)), (member, n, text)
                assert text.count(". ") <= 2, (member, n, text)


def test_a_pass_of_one_day_that_carries_cobb_or_the_chalk_is_not_quiet() -> None:
    assert said(range(4, 5), later=2, met=MET) == later(count("days", 2), at("cobb", "idle", range(4, 5), weekday="Thursday"))
    assert said(range(6, 7), later=2) == later(count("days", 2), at("chalk", "moved", range(6, 7), weekday="Saturday"))
    assert said(range(3, 4), later=2) == later(count("day_quiet", weekday="Wednesday"))  # a day that carries nothing is
    assert "quiet" not in said(range(4, 5), later=2) and "quiet" not in said(range(6, 7), later=2)
