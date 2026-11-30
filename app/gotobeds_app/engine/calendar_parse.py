"""The calendar format: a JSON-shaped dict in, a `Calendar` out. Unknown and missing fields are refused at every level.

```
{"first_day": "YYYY-MM-DD",         # day one; its year only lays out the weekdays and is never shown
 "feasts": [{"id": str, "name": str, "when": When}, ...],
 "events": [{"id": str, "name": str, "when": When,
             "village_name": str,   # optional: shown beside the weekday on the days it holds
             "hour": int,           # optional: hour of day, 0-23
             "closes": [slot, ...]  # optional: "morning" | "afternoon" | "night", closed on the days it holds
            }, ...],
 "moon": {"source": str,            # where the dates come from
          "phases": [{"date": "YYYY-MM-DD", "phase": "new" | "first_quarter" | "full" | "last_quarter"}, ...]}}

When: {"weekdays": ["monday" .. "sunday"],                     # each part is optional, at least one is given
       "each_year": [{"from": "MM-DD", "to": "MM-DD"}, ...],   # "to" optional (a single day); from <= to; no 02-29
       "dates": ["YYYY-MM-DD", ...]}                           # explicit dates, for what moves
```
Ids are non-empty strings, unique across feasts and events together (a wait names one). Moon `phases` are ascending by
date and each is the principal phase that follows the one before it (new, first_quarter, full, last_quarter, new, ...);
the list may be empty."""

from collections.abc import Mapping
from datetime import date
from typing import Any, TypeGuard

from .calendar import WEEKDAYS, Calendar, Event, Feast
from .day import Slot
from .moon import PRINCIPAL, Moon, MoonTable
from .when import MonthDay, When


class CalendarFormatError(ValueError):
    """The data is not a calendar. `where` is the path to the offending part (`events[1].when.dates[0]`), `reason` a
    code: `missing_field`, `unknown_field`, `bad_type`, `bad_value`, `duplicate_id`, `out_of_order`."""

    def __init__(self, where: str, reason: str) -> None:
        super().__init__(f"{where}: {reason}")
        self.where = where
        self.reason = reason


def _is_map(x: object) -> TypeGuard[Mapping[str, Any]]:
    return isinstance(x, Mapping)


def _is_list(x: object) -> TypeGuard[list[Any]]:
    return isinstance(x, list)


def _obj(data: Any, where: str, required: tuple[str, ...], optional: tuple[str, ...] = ()) -> Mapping[str, Any]:
    if not _is_map(data):
        raise CalendarFormatError(where, "bad_type")
    for name in required:
        if name not in data:
            raise CalendarFormatError(f"{where}.{name}" if where else name, "missing_field")
    for name in data:
        if name not in required and name not in optional:
            raise CalendarFormatError(f"{where}.{name}" if where else str(name), "unknown_field")
    return data


def _list(data: Any, where: str) -> list[Any]:
    if not _is_list(data):
        raise CalendarFormatError(where, "bad_type")
    return data


def _text(data: Any, where: str) -> str:
    if not isinstance(data, str) or not data:
        raise CalendarFormatError(where, "bad_type")
    return data


def _date(data: Any, where: str) -> date:
    try:
        return date.fromisoformat(_text(data, where))
    except ValueError:
        raise CalendarFormatError(where, "bad_value") from None


def _month_day(data: Any, where: str) -> MonthDay:
    text = _text(data, where)
    try:
        parsed = date.fromisoformat(f"2025-{text}")  # 2025 is no leap year, so 02-29 is refused
    except ValueError:
        raise CalendarFormatError(where, "bad_value") from None
    if len(text) != 5:
        raise CalendarFormatError(where, "bad_value")
    return parsed.month, parsed.day


def _range(data: Any, where: str) -> tuple[MonthDay, MonthDay]:
    obj = _obj(data, where, ("from",), ("to",))
    start = _month_day(obj["from"], f"{where}.from")
    end = _month_day(obj["to"], f"{where}.to") if "to" in obj else start
    if end < start:
        raise CalendarFormatError(where, "bad_value")
    return start, end


def _when(data: Any, where: str) -> When:
    obj = _obj(data, where, (), ("weekdays", "each_year", "dates"))
    if not any(obj.get(k) for k in obj):
        raise CalendarFormatError(where, "bad_value")
    days: set[int] = set()
    for i, name in enumerate(_list(obj.get("weekdays", []), f"{where}.weekdays")):
        if name not in WEEKDAYS:
            raise CalendarFormatError(f"{where}.weekdays[{i}]", "bad_value")
        days.add(WEEKDAYS.index(name))
    yearly = tuple(_range(r, f"{where}.each_year[{i}]") for i, r in enumerate(_list(obj.get("each_year", []), f"{where}.each_year")))
    dates = frozenset(_date(d, f"{where}.dates[{i}]") for i, d in enumerate(_list(obj.get("dates", []), f"{where}.dates")))
    return When(frozenset(days), yearly, dates)


def _slots(data: Any, where: str) -> frozenset[Slot]:
    out: set[Slot] = set()
    for i, name in enumerate(_list(data, where)):
        try:
            out.add(Slot(_text(name, f"{where}[{i}]")))
        except ValueError:
            raise CalendarFormatError(f"{where}[{i}]", "bad_value") from None
    return frozenset(out)


def _hour(data: Any, where: str) -> int:
    if type(data) is not int:
        raise CalendarFormatError(where, "bad_type")
    if not 0 <= data <= 23:
        raise CalendarFormatError(where, "bad_value")
    return data


def _feast(data: Any, where: str) -> Feast:
    obj = _obj(data, where, ("id", "name", "when"))
    return Feast(_text(obj["id"], f"{where}.id"), _text(obj["name"], f"{where}.name"), _when(obj["when"], f"{where}.when"))


def _event(data: Any, where: str) -> Event:
    obj = _obj(data, where, ("id", "name", "when"), ("village_name", "hour", "closes"))
    village = _text(obj["village_name"], f"{where}.village_name") if "village_name" in obj else None
    hour = _hour(obj["hour"], f"{where}.hour") if "hour" in obj else None
    closes = _slots(obj["closes"], f"{where}.closes") if "closes" in obj else frozenset[Slot]()
    return Event(_text(obj["id"], f"{where}.id"), _text(obj["name"], f"{where}.name"), _when(obj["when"], f"{where}.when"),
                 village, hour, closes)


def _moon(data: Any, where: str) -> MoonTable:
    obj = _obj(data, where, ("source", "phases"))
    _text(obj["source"], f"{where}.source")
    phases: list[tuple[date, Moon]] = []
    for i, entry in enumerate(_list(obj["phases"], f"{where}.phases")):
        at = f"{where}.phases[{i}]"
        item = _obj(entry, at, ("date", "phase"))
        try:
            phase = Moon(_text(item["phase"], f"{at}.phase"))
        except ValueError:
            raise CalendarFormatError(f"{at}.phase", "bad_value") from None
        if phase not in PRINCIPAL:
            raise CalendarFormatError(f"{at}.phase", "bad_value")
        phases.append((_date(item["date"], f"{at}.date"), phase))
        if i and not (phases[-2][0] < phases[-1][0] and PRINCIPAL[(PRINCIPAL.index(phases[-2][1]) + 1) % 4] == phase):
            raise CalendarFormatError(at, "out_of_order")
    return MoonTable(tuple(phases))


def calendar_from_data(data: Any) -> Calendar:
    """The calendar the data describes, or `CalendarFormatError(where, reason)`."""
    obj = _obj(data, "", ("first_day", "feasts", "events", "moon"))
    feasts = tuple(_feast(f, f"feasts[{i}]") for i, f in enumerate(_list(obj["feasts"], "feasts")))
    events = tuple(_event(e, f"events[{i}]") for i, e in enumerate(_list(obj["events"], "events")))
    seen: set[str] = set()
    for where, item in [*((f"feasts[{i}].id", f) for i, f in enumerate(feasts)), *((f"events[{i}].id", e) for i, e in enumerate(events))]:
        if item.id in seen:
            raise CalendarFormatError(where, "duplicate_id")
        seen.add(item.id)
    return Calendar(_date(obj["first_day"], "first_day"), feasts, events, _moon(obj["moon"], "moon"))
