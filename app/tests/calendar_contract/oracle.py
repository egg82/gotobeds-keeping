"""What the documented rules say, restated over plain calendar data (build.py dicts) and real dates: the expected value
the engine's facts, moon, closed slots and wait landing day are compared with."""
import datetime as dt

from gotobeds_app.engine import SLOT_HOURS, DayFacts, Mark, Moon, Slot
from tests.calendar_contract.build import BETWEEN_NAMES, SLOT_NAMES, WEEKDAYS, Data

SEARCH = 400  # "within the next 400 days"


def date_of(data: Data, day: int) -> dt.date:
    return dt.date.fromisoformat(data["first_day"]) + dt.timedelta(days=day - 1)


def holds(when: Data, d: dt.date) -> bool:
    """A day matches if any part of the rule matches."""
    if WEEKDAYS[d.weekday()] in when.get("weekdays", []):
        return True
    for r in when.get("each_year", []):
        lo = tuple(int(x) for x in r["from"].split("-"))
        hi = tuple(int(x) for x in r.get("to", r["from"]).split("-"))
        if lo <= (d.month, d.day) <= hi:
            return True
    return d.isoformat() in when.get("dates", [])


def starts(when: Data, d: dt.date) -> bool:
    return holds(when, d) and not holds(when, d - dt.timedelta(days=1))


def entry(data: Data, target: str) -> Data | None:
    for item in data["feasts"] + data["events"]:
        if item["id"] == target:
            return item
    return None


def next_start(data: Data, day: int, target: str) -> int | None | str:
    """The landing day; None if no start in offsets 1-399; "edge" when the only start is at 400 or later (unspecified)."""
    item = entry(data, target)
    assert item is not None
    for offset in range(1, SEARCH):
        if starts(item["when"], date_of(data, day + offset)):
            return day + offset
    return "edge" if starts(item["when"], date_of(data, day + SEARCH)) else None


def moon_on(data: Data, d: dt.date) -> Moon | None:
    phases = [(dt.date.fromisoformat(p["date"]), p["phase"]) for p in data["moon"]["phases"]]
    before = [p for p in phases if p[0] <= d]
    if not before or d > phases[-1][0]:
        return None
    when, phase = before[-1]
    return Moon(phase) if when == d else Moon(BETWEEN_NAMES[phase])


def facts(data: Data, day: int) -> DayFacts:
    d = date_of(data, day)
    feasts = [f for f in data["feasts"] if holds(f["when"], d)]
    events = [e for e in data["events"] if holds(e["when"], d)]
    closes = {c for e in events for c in e.get("closes", [])}
    return DayFacts(
        day=day,
        month=d.month,
        day_of_month=d.day,
        weekday=WEEKDAYS[d.weekday()],
        feast=Mark(feasts[0]["id"], feasts[0]["name"], None) if feasts else None,
        village_names=tuple(e["village_name"] for e in events if "village_name" in e),
        moon=moon_on(data, d),
        events=tuple(Mark(e["id"], e["name"], e.get("hour")) for e in events),
        closed=tuple(Slot(s) for s in SLOT_NAMES if s in closes),
    )


def entering_hours(data: Data, day: int, slot: Slot) -> int:
    return 0 if slot in facts(data, day).closed else SLOT_HOURS[slot]
