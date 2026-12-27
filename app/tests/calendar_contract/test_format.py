"""The calendar data format: what `calendar_from_data` accepts, and the `CalendarFormatError(where, reason)` for the rest."""
from typing import Any

import pytest

from gotobeds_app.engine import Calendar, CalendarFormatError, calendar_from_data
from tests.calendar_contract.build import Data, deep, full_data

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
UNKNOWN: list[Path] = [
    (), ("feasts", 0), ("events", 0), ("feasts", 0, "when"), ("events", 1, "when"), EACH, ("moon",), (*PH, 0),
]
BAD_VALUE: list[tuple[Path, Any]] = [
    (("events", 1, "when", "weekdays", 0), "funday"), (("events", 1, "when", "weekdays", 0), "Monday"),
    ((*EACH, "from"), "13-01"), ((*EACH, "from"), "02-29"), ((*EACH, "to"), "02-29"),
    (("events", 0, "hour"), 24), (("events", 0, "closes", 0), "dusk"), ((*PH, 0, "phase"), "waxing_crescent"),
]
DUPLICATES: list[tuple[Path, str]] = [(("events", 0, "id"), "harvest"), (("feasts", 1, "id"), "harvest")]


def test_the_full_example_is_a_calendar() -> None:
    assert isinstance(calendar_from_data(full_data()), Calendar)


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


@pytest.mark.parametrize(("path", "value"), BAD_VALUE, ids=label)
def test_the_right_type_with_a_wrong_value_is_bad_value(path: Path, value: Any) -> None:
    err = refusal(edit(full_data(), path, value))
    assert err.reason == "bad_value"
    assert err.where.startswith(where_of(path[:-1]))


@pytest.mark.parametrize(("path", "ident"), DUPLICATES, ids=label)
def test_an_id_used_twice_is_duplicate_id_across_feasts_and_events(path: Path, ident: str) -> None:
    assert refusal(edit(full_data(), path, ident)).reason == "duplicate_id"


def test_phases_that_go_back_in_time_are_out_of_order() -> None:
    err = refusal(edit(full_data(), (*PH, 1, "date"), "2031-02-20"))
    assert err.reason == "out_of_order"


def test_a_phase_that_does_not_follow_the_one_before_is_refused() -> None:
    assert isinstance(refusal(edit(full_data(), (*PH, 1, "phase"), "full")), CalendarFormatError)


def test_a_yearly_range_ending_before_it_starts_is_refused() -> None:
    assert isinstance(refusal(edit(full_data(), (*EACH, "to"), "09-19")), CalendarFormatError)


def test_a_when_with_no_part_is_refused() -> None:
    assert isinstance(refusal(edit(full_data(), ("feasts", 0, "when"), {})), CalendarFormatError)
