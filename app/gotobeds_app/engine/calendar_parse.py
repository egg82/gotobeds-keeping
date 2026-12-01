"""The calendar format: a JSON-shaped dict in, a `Calendar` out. Unknown and missing fields are refused at every level.

```
{"first_day": "YYYY-MM-DD",         # day one; its year only lays out the weekdays and is never shown
 "feasts": [{"id": str, "name": str, "when": When}, ...],
 "events": [{"id": str, "name": str, "when": When,
             "village_name": str,   # optional: shown beside the weekday on the days it holds
             "hour": int,           # optional: hour of day, 0-23
             "closes": [slot, ...]  # optional: "morning" | "afternoon" | "night", closed on the days it holds
             "closes_in_ending": str  # optional, with `closes`: the closure holds only in the ending with this id
             "closes_after": str    # optional, with `closes_in_ending`: a feast id; the closure holds only after its first day
            }, ...],
 "moon": {"source": str,            # where the dates come from
          "phases": [{"date": "YYYY-MM-DD", "phase": "new" | "first_quarter" | "full" | "last_quarter"}, ...]},
 "seasons": [{"id": str, "when": When}, ...],   # optional; the first that holds a day is its season, and together
                                                # they must hold every day of the year
 "weather": [{"id": str, "when": When}, ...],  # optional; the first that holds a day is its weather
 "water": {"read_on": str,          # optional: the event on whose days the post is read
           "start_inches": int,     # 1-240: what the door showed on the last reading before day one
           "weekly": [int x 12]}}   # inches moved between readings, by month, January first; each non-zero, -12 to 12

When: {"weekdays": ["monday" .. "sunday"],                     # each part is optional, at least one is given
       "each_year": [{"from": "MM-DD", "to": "MM-DD"}, ...],   # "to" optional (a single day); from <= to; no 02-29
       "dates": ["YYYY-MM-DD", ...]}                           # explicit dates, for what moves
```
Ids are non-empty strings, unique across feasts and events together (a wait names one). Moon `phases` are ascending by
date and each is the principal phase that follows the one before it (new, first_quarter, full, last_quarter, new, ...);
the list may be empty."""

from datetime import date, timedelta
from typing import Any

from .calendar import WEEKDAYS, Calendar, Event, Feast, Spell
from .day import Slot
from .fields import count, faults_as, listed, obj, text
from .moon import PRINCIPAL, Moon, MoonTable
from .water import Water
from .when import MonthDay, When


class CalendarFormatError(ValueError):
    """The data is not a calendar. `where` is the path to the offending part (`events[1].when.dates[0]`), `reason` a
    code: `missing_field`, `unknown_field`, `bad_type`, `bad_value`, `duplicate_id`, `out_of_order`."""

    def __init__(self, where: str, reason: str) -> None:
        super().__init__(f"{where}: {reason}")
        self.where = where
        self.reason = reason


def _date(data: Any, where: str) -> date:
    try:
        return date.fromisoformat(text(data, where))
    except ValueError:
        raise CalendarFormatError(where, "bad_value") from None


def _month_day(data: Any, where: str) -> MonthDay:
    md = text(data, where)
    try:
        parsed = date.fromisoformat(f"2025-{md}")  # 2025 is no leap year, so 02-29 is refused
    except ValueError:
        raise CalendarFormatError(where, "bad_value") from None
    if len(md) != 5:
        raise CalendarFormatError(where, "bad_value")
    return parsed.month, parsed.day


def _range(data: Any, where: str) -> tuple[MonthDay, MonthDay]:
    o = obj(data, where, ("from",), ("to",))
    start = _month_day(o["from"], f"{where}.from")
    end = _month_day(o["to"], f"{where}.to") if "to" in o else start
    if end < start:
        raise CalendarFormatError(where, "bad_value")
    return start, end


def _when(data: Any, where: str) -> When:
    o = obj(data, where, (), ("weekdays", "each_year", "dates"))
    if not any(o.get(k) for k in o):
        raise CalendarFormatError(where, "bad_value")
    days: set[int] = set()
    for i, name in enumerate(listed(o.get("weekdays", []), f"{where}.weekdays")):
        if name not in WEEKDAYS:
            raise CalendarFormatError(f"{where}.weekdays[{i}]", "bad_value")
        days.add(WEEKDAYS.index(name))
    yearly = tuple(_range(r, f"{where}.each_year[{i}]") for i, r in enumerate(listed(o.get("each_year", []), f"{where}.each_year")))
    dates = frozenset(_date(d, f"{where}.dates[{i}]") for i, d in enumerate(listed(o.get("dates", []), f"{where}.dates")))
    return When(frozenset(days), yearly, dates)


def _slots(data: Any, where: str) -> frozenset[Slot]:
    out: set[Slot] = set()
    for i, name in enumerate(listed(data, where)):
        try:
            out.add(Slot(text(name, f"{where}[{i}]")))
        except ValueError:
            raise CalendarFormatError(f"{where}[{i}]", "bad_value") from None
    return frozenset(out)


def _hour(data: Any, where: str) -> int:
    return count(data, where, 0, 23)


def _feast(data: Any, where: str) -> Feast:
    o = obj(data, where, ("id", "name", "when"))
    return Feast(text(o["id"], f"{where}.id"), text(o["name"], f"{where}.name"), _when(o["when"], f"{where}.when"))


def _event(data: Any, where: str) -> Event:
    o = obj(data, where, ("id", "name", "when"), ("village_name", "hour", "closes", "closes_in_ending", "closes_after"))
    village = text(o["village_name"], f"{where}.village_name") if "village_name" in o else None
    hour = _hour(o["hour"], f"{where}.hour") if "hour" in o else None
    closes = _slots(o["closes"], f"{where}.closes") if "closes" in o else frozenset[Slot]()
    ending = text(o["closes_in_ending"], f"{where}.closes_in_ending") if "closes_in_ending" in o else None
    if ending is not None and not closes:
        raise CalendarFormatError(f"{where}.closes_in_ending", "bad_value")
    after = text(o["closes_after"], f"{where}.closes_after") if "closes_after" in o else None
    if after is not None and ending is None:
        raise CalendarFormatError(f"{where}.closes_after", "bad_value")
    return Event(text(o["id"], f"{where}.id"), text(o["name"], f"{where}.name"), _when(o["when"], f"{where}.when"),
                 village, hour, closes, ending, after)


def _spells(data: Any, where: str) -> tuple[Spell, ...]:
    spells: list[Spell] = []
    for i, item in enumerate(listed(data, where)):
        o = obj(item, f"{where}[{i}]", ("id", "when"))
        spells.append(Spell(text(o["id"], f"{where}[{i}].id"), _when(o["when"], f"{where}[{i}].when")))
    return tuple(spells)


def _whole_year(seasons: tuple[Spell, ...]) -> None:
    """Every day of a leap year has a season, so a day's season is never unknown."""
    if seasons and any(not any(s.when.holds(day) for s in seasons) for day in (date(2028, 1, 1) + timedelta(n) for n in range(366))):
        raise CalendarFormatError("seasons", "bad_value")


def _moon(data: Any, where: str) -> MoonTable:
    o = obj(data, where, ("source", "phases"))
    text(o["source"], f"{where}.source")
    phases: list[tuple[date, Moon]] = []
    for i, entry in enumerate(listed(o["phases"], f"{where}.phases")):
        at = f"{where}.phases[{i}]"
        item = obj(entry, at, ("date", "phase"))
        try:
            phase = Moon(text(item["phase"], f"{at}.phase"))
        except ValueError:
            raise CalendarFormatError(f"{at}.phase", "bad_value") from None
        if phase not in PRINCIPAL:
            raise CalendarFormatError(f"{at}.phase", "bad_value")
        phases.append((_date(item["date"], f"{at}.date"), phase))
        if i and not (phases[-2][0] < phases[-1][0] and PRINCIPAL[(PRINCIPAL.index(phases[-2][1]) + 1) % 4] == phase):
            raise CalendarFormatError(at, "out_of_order")
    return MoonTable(tuple(phases))


def _step(data: Any, where: str) -> int:
    if not isinstance(data, int) or isinstance(data, bool):
        raise CalendarFormatError(where, "bad_type")
    if data == 0 or abs(data) > 12:
        raise CalendarFormatError(where, "bad_value")
    return data


def _water(data: Any, where: str, events: tuple[Event, ...]) -> Water:
    o = obj(data, where, ("read_on", "start_inches", "weekly"))
    read_on = text(o["read_on"], f"{where}.read_on")
    if read_on not in {e.id for e in events}:
        raise CalendarFormatError(f"{where}.read_on", "bad_value")
    weekly = listed(o["weekly"], f"{where}.weekly")
    if len(weekly) != 12:
        raise CalendarFormatError(f"{where}.weekly", "bad_value")
    return Water(read_on, count(o["start_inches"], f"{where}.start_inches", 1, 240),
                 tuple(_step(x, f"{where}.weekly[{i}]") for i, x in enumerate(weekly)))


@faults_as(CalendarFormatError)
def calendar_from_data(data: Any) -> Calendar:
    """The calendar the data describes, or `CalendarFormatError(where, reason)`."""
    o = obj(data, "", ("first_day", "feasts", "events", "moon"), ("seasons", "weather", "water"))
    feasts = tuple(_feast(f, f"feasts[{i}]") for i, f in enumerate(listed(o["feasts"], "feasts")))
    events = tuple(_event(e, f"events[{i}]") for i, e in enumerate(listed(o["events"], "events")))
    seen: set[str] = set()
    for where, item in [*((f"feasts[{i}].id", f) for i, f in enumerate(feasts)), *((f"events[{i}].id", e) for i, e in enumerate(events))]:
        if item.id in seen:
            raise CalendarFormatError(where, "duplicate_id")
        seen.add(item.id)
    for i, e in enumerate(events):
        if e.closes_after is not None and not any(f.id == e.closes_after for f in feasts):
            raise CalendarFormatError(f"events[{i}].closes_after", "bad_value")
    seasons = _spells(o.get("seasons", []), "seasons")
    _whole_year(seasons)
    water = _water(o["water"], "water", events) if "water" in o else None
    return Calendar(_date(o["first_day"], "first_day"), feasts, events, _moon(o["moon"], "moon"), seasons,
                    _spells(o.get("weather", []), "weather"), water)
