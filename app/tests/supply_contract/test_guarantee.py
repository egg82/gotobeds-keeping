"""Accepted work's ingredients are offered in time: the content check (`not_offered_in_time`), a seeded sweep of it
against an independent count of the carter's days, and the simulator's two supply checks going
red on planted violations."""
import datetime as dt
import random
from dataclasses import replace

from gotobeds_app.content import Problem, check_content
from gotobeds_app.services import shipped
from gotobeds_app.content.cases import cases_from_data
from gotobeds_app.engine import Calendar, Open, Serve, World, apply, new_game, schedule
from gotobeds_app.sim.supply import check_supply_dates, check_window
from tests.calendar_contract.build import cal, event
from tests.content_contract.build import Data, content, data, put

WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
OWES = ("visits", 0, "on_outcome", "o_tea", "hands_over")


def owing(due_in_days: int = 5, day: int = 1, inputs: dict[str, int] | None = None) -> Data:
    """`data()` with ann's tea outcome owing balm, made from salt (only the carter brings it), ann placed on `day`."""
    d = data()
    d["ingredients"].append({"id": "salt", "name": "Salt", "from": [{"kind": "event", "event": "carter"}], "source": "draft"})
    d["recipes"].append({"id": "balm", "inputs": inputs or {"salt": 1}, "hours": 1, "makes": "balm",
                         "known_from": {"day": 1, "slot": "morning"}, "source": "draft"})
    put(d, OWES, "balm")
    put(d, ("visits", 0, "due_in_days"), due_in_days)
    put(d, ("days", "played", 0, "day"), day)
    return d


def carter_on(*weekdays: str) -> Calendar:
    return cal("2000-01-01", events=[event("carter", {"weekdays": list(weekdays)}), event("market", {"weekdays": ["saturday"]})])


def supply_problems(d: Data, calendar: Calendar) -> list[Problem]:
    return [p for p in check_content(content(d), calendar, cases_from_data(d["cases"])) if p.reason == "not_offered_in_time"]


def _carter_in_window(weekdays: set[str] | frozenset[str], first: int, last: int) -> bool:
    start = dt.date(2000, 1, 1)
    return any(WEEKDAYS[(start + dt.timedelta(days=d - 1)).weekday()] in weekdays for d in range(first, last + 1))


def test_a_seeded_sweep_flags_exactly_the_windows_with_no_carter_day() -> None:
    rng = random.Random(74)
    flagged = clear = 0
    for _ in range(300):
        weekdays: set[str] = set(rng.sample(WEEKDAYS, rng.randint(1, 3)))
        day, due = rng.randint(1, 20), rng.randint(1, 8)
        found = supply_problems(owing(due_in_days=due, day=day), carter_on(*sorted(weekdays)))
        expected = not _carter_in_window(weekdays, day, day + due)
        assert bool(found) == expected, (sorted(weekdays), day, due)
        flagged, clear = flagged + expected, clear + (not expected)
    assert flagged > 20 and clear > 20  # the sweep reached both outcomes


def test_the_simulators_window_check_goes_red_on_work_accepted_with_no_ingredient_coming() -> None:
    d, calendar = owing(due_in_days=2), carter_on("tuesday")
    w = World(calendar, content(d))
    before = new_game(1, w)
    after = replace(before, ledger=(Open("ann_visit", 3, owes="balm", outcome="o_tea"),))
    serve = Serve("ann_visit", "c_sleepless", "r_tea")
    assert check_window(before, after, serve, w)
    assert check_window(before, replace(after, ledger=(Open("ann_visit", 4, owes="balm", outcome="o_tea"),)), serve, w) == []
    assert check_window(replace(before, beat=1), after, serve, w) == []  # served from the wall: the player's shorter window


def test_the_simulators_dates_check_goes_red_when_a_certain_day_shown_is_not_what_comes() -> None:
    lib = shipped()
    w = lib.world()
    before = new_game(1, w)
    after = apply(before, Serve("bryony_gran_tired", "gran_tired", "tonic"), w)
    shown = schedule(before, w).certain
    assert check_supply_dates(shown, after, w) == []
    day_two = shown[1]
    assert check_supply_dates((replace(day_two, arrivals=day_two.arrivals[1:]),), after, w)
    assert check_supply_dates((replace(day_two, expected=("wilf",)),), after, w)
    passed = replace(after, day=3)
    assert check_supply_dates((replace(shown[0], arrivals=()),), passed, w)
