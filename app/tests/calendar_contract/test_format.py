"""The calendar data format: what `calendar_from_data` accepts, and the `CalendarFormatError(where, reason)` for the rest."""
import dataclasses
import datetime as dt
from typing import Any

import pytest

from gotobeds_app.engine import Calendar, CalendarFormatError, calendar_from_data
from tests.calendar_contract.build import Data, deep, feast, full_data, make

Path = tuple[str | int, ...]
GONE = object()


def edit(data: Data, path: Path, value: Any) -> Data:
    """A copy of `data` with the part at `path` set to `value`, or removed when `value` is GONE."""
    out = deep(data)
    node: Any = out
    for key in path[:-1]:
        node = node[key]
    if value is GONE:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    return out


def where_of(path: Path) -> str:
    return "".join(f"[{k}]" if isinstance(k, int) else f".{k}" for k in path).lstrip(".")


def label(x: object) -> str:
    return (where_of(x) or "top") if isinstance(x, tuple) else repr(x)  # pyright: ignore[reportUnknownArgumentType] -- tuples here are Paths


def refusal(data: Any) -> CalendarFormatError:
    with pytest.raises(CalendarFormatError) as caught:
        calendar_from_data(data)
    return caught.value


EACH = ("feasts", 0, "when", "each_year", 0)
PH = ("moon", "phases")
MISSING: list[Path] = [
    ("first_day",), ("feasts",), ("events",), ("moon",),
    ("feasts", 0, "id"), ("feasts", 0, "name"), ("feasts", 0, "when"),
    ("events", 0, "id"), ("events", 0, "name"), ("events", 0, "when"),
    ("moon", "source"), ("moon", "phases"), (*PH, 0, "date"), (*PH, 0, "phase"), (*EACH, "from"),
]
UNKNOWN: list[Path] = [
    (), ("feasts", 0), ("events", 0), ("feasts", 0, "when"), ("events", 1, "when"), EACH, ("moon",), (*PH, 0),
]
BAD_TYPE: list[tuple[Path, Any]] = [
    (("feasts",), "x"), (("feasts",), [1]), (("events",), {}), (("events",), [None]),
    (("feasts", 0, "id"), 5), (("feasts", 0, "name"), 5), (("events", 0, "id"), 5), (("events", 0, "name"), None),
    (("events", 0, "village_name"), 5), (("events", 0, "hour"), "9"), (("events", 0, "hour"), 9.5),
    (("events", 0, "closes"), "afternoon"),
    (("feasts", 0, "when"), []), (("events", 1, "when", "weekdays"), "monday"), (("feasts", 0, "when", "weekdays"), 5),
    (("feasts", 0, "when", "each_year"), {"a": 1}), (("feasts", 0, "when", "each_year", 0), 5), ((*EACH, "from"), 5),
    ((*EACH, "to"), 5), (("feasts", 1, "when", "dates"), "2031-12-21"),
    (("moon",), []), (("moon", "source"), 5), (("moon", "phases"), {}), (("moon", "phases", 0), 5),
]
WRONG_TYPE_INSIDE_A_STRING_FIELD: list[tuple[Path, Any]] = [
    (("first_day",), 5), (("feasts", 0, "id"), ""), (("events", 0, "closes", 0), 1),
    (("events", 1, "when", "weekdays", 0), 1), (("feasts", 1, "when", "dates", 0), 20311221),
    ((*PH, 0, "date"), 5), ((*PH, 0, "phase"), 5),
]
BAD_VALUE: list[tuple[Path, Any]] = [
    (("first_day",), "03/03/2031"), (("first_day",), "2031-02-30"), (("first_day",), ""),
    (("events", 1, "when", "weekdays", 0), "funday"), (("events", 1, "when", "weekdays", 0), "Monday"),
    ((*EACH, "from"), "13-01"), ((*EACH, "from"), "02-29"), ((*EACH, "from"), "02-30"), ((*EACH, "from"), "nope"),
    ((*EACH, "to"), "02-29"),
    (("feasts", 1, "when", "dates", 0), "2031-02-30"), (("feasts", 1, "when", "dates", 0), "tomorrow"),
    (("events", 0, "hour"), -1), (("events", 0, "hour"), 24), (("events", 0, "closes", 0), "dusk"),
    ((*PH, 0, "phase"), "waxing_crescent"), ((*PH, 0, "phase"), "bogus"), ((*PH, 0, "date"), "later"),
]
DUPLICATES: list[tuple[Path, str]] = [
    (("events", 0, "id"), "harvest"), (("feasts", 1, "id"), "harvest"), (("events", 1, "id"), "market"),
    (("feasts", 1, "id"), "fair"),
]


def test_the_full_example_is_a_calendar() -> None:
    assert isinstance(calendar_from_data(full_data()), Calendar)


def test_the_smallest_calendar_is_valid() -> None:
    calendar = calendar_from_data(make("2031-03-03"))
    assert calendar.first_day == dt.date(2031, 3, 3)
    assert calendar.date_of(1) == dt.date(2031, 3, 3)
    assert calendar.date_of(30) == dt.date(2031, 4, 1)


def test_reading_the_data_leaves_it_untouched() -> None:
    data = full_data()
    calendar_from_data(data)
    assert data == full_data()


def test_equal_data_gives_equal_calendars() -> None:
    a, b = calendar_from_data(full_data()), calendar_from_data(full_data())
    assert a == b and hash(a) == hash(b)
    assert a != calendar_from_data(edit(full_data(), ("first_day",), "2031-03-04"))


def test_a_calendar_is_an_immutable_value() -> None:
    calendar = calendar_from_data(full_data())
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(calendar, "first_day", dt.date(2000, 1, 1))


@pytest.mark.parametrize("part", ["weekdays", "each_year", "dates"])
def test_each_part_of_a_when_stands_alone(part: str) -> None:
    whens: Data = {
        "weekdays": {"weekdays": ["sunday"]},
        "each_year": {"each_year": [{"from": "01-01"}]},
        "dates": {"dates": ["2031-01-01"]},
    }
    assert isinstance(calendar_from_data(make("2031-01-01", [feast("x", whens[part])])), Calendar)


def test_a_yearly_range_may_be_one_day_with_or_without_to() -> None:
    for r in ({"from": "04-04"}, {"from": "04-04", "to": "04-04"}, {"from": "12-31", "to": "12-31"}):
        assert isinstance(calendar_from_data(make(feasts=[feast("x", {"each_year": [r]})])), Calendar)


def test_a_leap_day_is_fine_as_an_explicit_date() -> None:
    assert isinstance(calendar_from_data(make(feasts=[feast("x", {"dates": ["2032-02-29"]})])), Calendar)


def test_every_documented_slot_and_hour_bound_is_valid() -> None:
    for hour in (0, 23):
        data = edit(full_data(), ("events", 0, "hour"), hour)
        assert isinstance(calendar_from_data(edit(data, ("events", 0, "closes"), ["morning", "afternoon", "night"])), Calendar)


def test_a_moon_may_have_no_phases_and_start_at_any_principal_phase() -> None:
    assert isinstance(calendar_from_data(make()), Calendar)
    for phase in ("new", "first_quarter", "full", "last_quarter"):
        data = make(phases=[{"date": "2031-03-01", "phase": phase}])
        assert isinstance(calendar_from_data(data), Calendar)


def test_the_phase_cycle_wraps_from_last_quarter_to_new() -> None:
    cycle = ["new", "first_quarter", "full", "last_quarter", "new", "first_quarter"]
    phases = [{"date": f"2031-03-{i + 1:02d}", "phase": p} for i, p in enumerate(cycle)]
    assert isinstance(calendar_from_data(make(phases=phases)), Calendar)


@pytest.mark.parametrize("path", MISSING, ids=where_of)
def test_a_missing_field_is_missing_field(path: Path) -> None:
    err = refusal(edit(full_data(), path, GONE))
    assert err.reason == "missing_field"
    assert err.where.startswith(where_of(path[:-1]))


@pytest.mark.parametrize("path", UNKNOWN, ids=label)
def test_an_unknown_field_is_unknown_field_at_every_level(path: Path) -> None:
    data = deep(full_data())
    node: Any = data
    for key in path:
        node = node[key]
    node["surprise"] = 1
    err = refusal(data)
    assert err.reason == "unknown_field"
    assert err.where.startswith(where_of(path))


@pytest.mark.parametrize("bad", [[], None, "calendar", 5])
def test_data_that_is_not_a_dict_is_bad_type(bad: Any) -> None:
    assert refusal(bad).reason == "bad_type"


@pytest.mark.parametrize(("path", "value"), BAD_TYPE, ids=label)
def test_a_wrong_json_type_is_bad_type(path: Path, value: Any) -> None:
    err = refusal(edit(full_data(), path, value))
    assert err.reason == "bad_type"
    assert err.where.startswith(where_of(path[:-1]))


@pytest.mark.parametrize(("path", "value"), BAD_VALUE, ids=label)
def test_the_right_type_with_a_wrong_value_is_bad_value(path: Path, value: Any) -> None:
    err = refusal(edit(full_data(), path, value))
    assert err.reason == "bad_value"
    assert err.where.startswith(where_of(path[:-1]))


@pytest.mark.parametrize(("path", "value"), WRONG_TYPE_INSIDE_A_STRING_FIELD, ids=label)
def test_a_non_string_where_a_string_is_coded_is_refused_as_type_or_value(path: Path, value: Any) -> None:
    """The reason codes are not defined for these (contract gap); the refusal and its place are."""
    err = refusal(edit(full_data(), path, value))
    assert err.reason in {"bad_type", "bad_value"}
    assert err.where.startswith(where_of(path[:-1]))


@pytest.mark.parametrize("path", [("feasts", 0, "id"), ("events", 0, "id")], ids=where_of)
def test_an_empty_id_is_refused(path: Path) -> None:
    assert isinstance(refusal(edit(full_data(), path, "")), CalendarFormatError)


def test_where_is_the_path_to_the_offending_part() -> None:
    data = make(events=[{"id": "a", "name": "A", "when": {"weekdays": ["friday"]}},
                        {"id": "b", "name": "B", "when": {"dates": ["2031-01-01", "tomorrow"]}}])
    data["events"][1]["when"]["dates"][0] = "not a date"
    err = refusal(data)
    assert (err.where, err.reason) == ("events[1].when.dates[0]", "bad_value")


@pytest.mark.parametrize(("path", "ident"), DUPLICATES, ids=label)
def test_an_id_used_twice_is_duplicate_id_across_feasts_and_events(path: Path, ident: str) -> None:
    assert refusal(edit(full_data(), path, ident)).reason == "duplicate_id"


def test_phases_that_go_back_in_time_are_out_of_order() -> None:
    err = refusal(edit(full_data(), (*PH, 1, "date"), "2031-02-20"))
    assert err.reason == "out_of_order"


@pytest.mark.parametrize("second", ["full", "last_quarter", "new"])
def test_a_phase_that_does_not_follow_the_one_before_is_refused(second: str) -> None:
    assert isinstance(refusal(edit(full_data(), (*PH, 1, "phase"), second)), CalendarFormatError)


def test_a_yearly_range_ending_before_it_starts_is_refused() -> None:
    assert isinstance(refusal(edit(full_data(), (*EACH, "to"), "09-19")), CalendarFormatError)


def test_a_when_with_no_part_is_refused() -> None:
    assert isinstance(refusal(edit(full_data(), ("feasts", 0, "when"), {})), CalendarFormatError)


def test_the_error_is_a_value_error_carrying_where_and_reason() -> None:
    err = refusal(edit(full_data(), ("first_day",), GONE))
    assert isinstance(err, ValueError)
    assert isinstance(err.where, str) and isinstance(err.reason, str)

