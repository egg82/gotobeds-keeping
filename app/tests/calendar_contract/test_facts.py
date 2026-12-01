"""Day facts: what `calendar.facts(day)` reports for a day, and that no year is ever among them."""
import dataclasses
import datetime as dt

import pytest

from gotobeds_app.engine import DayFacts, Mark, Slot, calendar_from_data
from tests.calendar_contract import oracle
from tests.calendar_contract.build import Data, cal, event, feast, gen_data, iso

SEEDS = range(60)


def test_facts_follow_the_real_calendar_from_a_known_saturday() -> None:
    """2000-01-01 was a Saturday; 2000 was a leap year, 2001 not."""
    calendar = cal("2000-01-01")
    expected = {
        1: ("saturday", 1, 1), 2: ("sunday", 1, 2), 3: ("monday", 1, 3), 32: ("tuesday", 2, 1),
        60: ("tuesday", 2, 29), 61: ("wednesday", 3, 1), 366: ("sunday", 12, 31), 367: ("monday", 1, 1),
        367 + 58: ("wednesday", 2, 28), 367 + 59: ("thursday", 3, 1),
    }
    for day, (weekday, month, dom) in expected.items():
        f = calendar.facts(day)
        assert (f.day, f.weekday, f.month, f.day_of_month) == (day, weekday, month, dom), day


def test_a_game_goes_on_for_years_with_no_end() -> None:
    f = cal("2000-01-01").facts(20000)
    assert f.day == 20000
    d = dt.date(2000, 1, 1) + dt.timedelta(days=19999)
    assert (f.month, f.day_of_month) == (d.month, d.day)


def test_a_day_with_nothing_on_it_is_plain() -> None:
    f = cal("2000-01-01").facts(5)
    assert (f.feast, f.village_names, f.events, f.closed, f.moon) == (None, (), (), (), None)


def test_the_facts_have_exactly_the_documented_fields() -> None:
    names = {f.name for f in dataclasses.fields(DayFacts)}
    assert names == {"day", "month", "day_of_month", "weekday", "feast", "village_names", "moon", "events", "closed", "season", "weather"}


@pytest.mark.parametrize("seed", SEEDS)
def test_facts_match_the_documented_rules_on_generated_calendars(seed: int) -> None:
    data = gen_data(seed)
    calendar = calendar_from_data(data)
    for day in range(1, 420):
        assert calendar.facts(day) == oracle.facts(data, day), (seed, day)


@pytest.mark.parametrize("seed", range(10))
def test_facts_are_a_pure_function_of_calendar_and_day(seed: int) -> None:
    calendar = calendar_from_data(gen_data(seed))
    first = [calendar.facts(d) for d in range(1, 120)]
    assert [calendar.facts(d) for d in reversed(range(1, 120))] == first[::-1]
    assert calendar_from_data(gen_data(seed)).facts(77) == first[76]


def test_no_year_appears_in_what_a_day_reports() -> None:
    data = cal("2043-06-01", [feast("f", {"each_year": [{"from": "06-10", "to": "06-12"}]})],
               [event("e", {"weekdays": ["friday"]}, village_name="Friday folk", hour=7, closes=["night"])])
    seen = 0
    for day in range(1, 900):
        facts = data.facts(day)
        text = repr(facts)
        assert not any(str(y) in text for y in range(2043, 2047)), text
        assert not any(isinstance(v, (dt.date, dt.datetime)) for v in dataclasses.astuple(facts))
        seen += facts.feast is not None
    assert seen > 3


@pytest.mark.parametrize("seed", range(20))
def test_the_start_year_only_lays_out_the_weekdays(seed: int) -> None:
    """Twenty-eight years on, with no explicit dates or moon, weeks and months fall alike, so every fact is equal."""
    data = gen_data(seed)
    for item in data["feasts"] + data["events"]:
        item["when"].pop("dates", None)
        if not item["when"]:
            item["when"]["weekdays"] = ["sunday"]
    data["moon"]["phases"] = []
    start = dt.date.fromisoformat(data["first_day"])
    start = start.replace(day=1) if (start.month, start.day) == (2, 29) else start
    a = calendar_from_data(dict(data, first_day=iso(start.replace(year=2000 + seed))))
    b = calendar_from_data(dict(data, first_day=iso(start.replace(year=2028 + seed))))
    assert [a.facts(d) for d in range(1, 800)] == [b.facts(d) for d in range(1, 800)]


def test_a_feast_is_the_first_listed_that_holds() -> None:
    sundays = {"weekdays": ["sunday"]}
    calendar = cal("2000-01-02", [feast("later", {"weekdays": ["monday"]}), feast("a", sundays), feast("b", sundays)])
    assert calendar.facts(1).feast == Mark("a", "A", None)
    assert calendar.facts(2).feast == Mark("later", "Later", None)
    assert calendar.facts(3).feast is None


def test_events_and_village_names_come_in_data_order() -> None:
    day = {"weekdays": ["sunday"]}
    events = [
        event("third", {"weekdays": ["monday"]}, village_name="never on sunday"),
        event("one", day, "One", village_name="Zeta", hour=5),
        event("two", day, "Two"),
        event("three", day, "Three", village_name="Alpha", hour=0),
    ]
    facts = cal("2000-01-02", events=events).facts(1)
    assert facts.events == (Mark("one", "One", 5), Mark("two", "Two", None), Mark("three", "Three", 0))
    assert facts.village_names == ("Zeta", "Alpha")


def test_a_feast_and_events_can_share_a_day() -> None:
    day = {"weekdays": ["sunday"]}
    facts = cal("2000-01-02", [feast("fe", day)], [event("ev", day)]).facts(1)
    assert facts.feast is not None and facts.feast.id == "fe"
    assert [m.id for m in facts.events] == ["ev"]


def test_closed_slots_are_in_slot_order_each_once() -> None:
    day = {"weekdays": ["sunday"]}
    events = [event("a", day, closes=["night", "morning"]), event("b", day, closes=["night"]),
              event("c", {"weekdays": ["monday"]}, closes=["afternoon"])]
    calendar = cal("2000-01-02", events=events)
    assert calendar.facts(1).closed == (Slot.MORNING, Slot.NIGHT)
    assert calendar.facts(2).closed == (Slot.AFTERNOON,)
    assert calendar.facts(3).closed == ()


def test_an_event_that_holds_off_this_day_closes_nothing_today() -> None:
    events = [event("a", {"dates": ["2000-01-03"]}, closes=["morning", "afternoon", "night"])]
    calendar = cal("2000-01-01", events=events)
    assert [calendar.facts(d).closed for d in (1, 2, 4)] == [(), (), ()]
    assert calendar.facts(3).closed == (Slot.MORNING, Slot.AFTERNOON, Slot.NIGHT)


@pytest.mark.parametrize(("range_", "inside", "outside"), [
    ({"from": "03-10", "to": "03-12"}, ["03-10", "03-11", "03-12"], ["03-09", "03-13"]),
    ({"from": "03-10"}, ["03-10"], ["03-09", "03-11"]),
    ({"from": "01-01", "to": "01-02"}, ["01-01", "01-02"], ["12-31", "01-03"]),
    ({"from": "02-27", "to": "03-01"}, ["02-27", "02-28", "03-01"], ["02-26", "03-02"]),
    ({"from": "12-30", "to": "12-31"}, ["12-30", "12-31"], ["12-29", "01-01"]),
])
def test_a_yearly_range_is_inclusive_and_repeats_every_year(range_: Data, inside: list[str], outside: list[str]) -> None:
    calendar = cal("2001-01-01", [feast("x", {"each_year": [range_]})])
    for day in range(1, 3 * 365):
        d = dt.date(2001, 1, 1) + dt.timedelta(days=day - 1)
        key = f"{d.month:02d}-{d.day:02d}"
        held = calendar.facts(day).feast is not None
        assert held == (key in inside), (key, held)
    assert all(key not in inside for key in outside)


def test_an_explicit_date_holds_only_that_date_and_a_leap_day_exists() -> None:
    calendar = cal("2031-12-01", [feast("x", {"dates": ["2032-02-29"]})])
    held = [d for d in range(1, 800) if calendar.facts(d).feast is not None]
    assert [calendar.date_of(d) for d in held] == [dt.date(2032, 2, 29)]


def test_a_day_matches_if_any_part_of_the_rule_matches() -> None:
    when = {"weekdays": ["monday"], "each_year": [{"from": "01-05"}], "dates": ["2000-01-07"]}
    calendar = cal("2000-01-01", [feast("x", when)])
    held = [d for d in range(1, 13) if calendar.facts(d).feast is not None]
    assert held == [3, 5, 7, 10]


def test_every_weekday_name_is_lower_case_monday_to_sunday() -> None:
    calendar = cal("2000-01-03")
    assert [calendar.facts(d).weekday for d in range(1, 8)] == [
        "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
