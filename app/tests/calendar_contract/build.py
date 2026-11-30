"""Calendar data for the calendar contract tests: hand-built dicts, a seeded generator and small helpers. Only the
engine's exports are used; the expected values come from oracle.py, which restates the documented rules."""
import copy
import datetime as dt
import random
from typing import Any

from gotobeds_app.engine import (
    Calendar,
    Command,
    EndSlot,
    Refused,
    SLOT_HOURS,
    Slot,
    State,
    Wait,
    WaitFor,
    World,
    apply,
    calendar_from_data,
    new_game,
)

Data = dict[str, Any]
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
SLOT_NAMES = ("morning", "afternoon", "night")
PRINCIPAL = ("new", "first_quarter", "full", "last_quarter")
MORNING_HOURS = SLOT_HOURS[Slot.MORNING]
BETWEEN_NAMES = {
    "new": "waxing_crescent",
    "first_quarter": "waxing_gibbous",
    "full": "waning_gibbous",
    "last_quarter": "waning_crescent",
}


def make(first_day: str = "2000-01-01", feasts: list[Data] | None = None, events: list[Data] | None = None,
         phases: list[Data] | None = None) -> Data:
    return {
        "first_day": first_day,
        "feasts": feasts or [],
        "events": events or [],
        "moon": {"source": "test almanac", "phases": phases or []},
    }


def feast(ident: str, when: Data, name: str | None = None) -> Data:
    return {"id": ident, "name": name or ident.title(), "when": when}


def event(ident: str, when: Data, name: str | None = None, **extra: Any) -> Data:
    return {"id": ident, "name": name or ident.title(), "when": when, **extra}


def cal(first_day: str = "2000-01-01", feasts: list[Data] | None = None, events: list[Data] | None = None,
        phases: list[Data] | None = None) -> Calendar:
    return calendar_from_data(make(first_day, feasts, events, phases))


def full_data() -> Data:
    """A valid calendar using every part of the format."""
    return {
        "first_day": "2031-03-03",
        "feasts": [
            feast("harvest", {"each_year": [{"from": "09-20", "to": "09-22"}]}, "Harvest Feast"),
            feast("midwinter", {"dates": ["2031-12-21"]}, "Midwinter"),
        ],
        "events": [
            event("market", {"weekdays": ["saturday"]}, "Market Day", village_name="Market", hour=9,
                  closes=["afternoon"]),
            event("fair", {"weekdays": ["monday"], "each_year": [{"from": "05-01"}], "dates": ["2031-06-06"]}, "Fair"),
        ],
        "moon": {"source": "almanac", "phases": [
            {"date": "2031-03-01", "phase": "new"},
            {"date": "2031-03-09", "phase": "first_quarter"},
        ]},
    }


def deep(data: Data) -> Data:
    return copy.deepcopy(data)


def iso(d: dt.date) -> str:
    return d.isoformat()


def md(d: dt.date) -> str:
    return f"{d.month:02d}-{d.day:02d}"


def ids(data: Data) -> list[str]:
    return [x["id"] for x in data["feasts"]] + [x["id"] for x in data["events"]]


def gen_when(rng: random.Random, first: dt.date) -> Data:
    """A random When with at least one part."""
    when: Data = {}
    kinds = rng.sample(["weekdays", "each_year", "dates"], rng.randint(1, 2))
    if "weekdays" in kinds:
        when["weekdays"] = rng.sample(WEEKDAYS, rng.randint(1, 3))
    if "each_year" in kinds:
        ranges: list[Data] = []
        for _ in range(rng.randint(1, 2)):
            start = rng.randint(0, 364)
            end = min(364, start + rng.choice([0, 0, 1, 2, 4]))
            lo, hi = dt.date(2001, 1, 1) + dt.timedelta(days=start), dt.date(2001, 1, 1) + dt.timedelta(days=end)
            ranges.append({"from": md(lo), "to": md(hi)} if end > start or rng.random() < 0.5 else {"from": md(lo)})
        when["each_year"] = ranges
    if "dates" in kinds:
        when["dates"] = [iso(first + dt.timedelta(days=rng.randint(-30, 450))) for _ in range(rng.randint(1, 3))]
    return when


def gen_moon(rng: random.Random, first: dt.date) -> list[Data]:
    if rng.random() < 0.2:
        return []
    when = first + dt.timedelta(days=rng.randint(-10, 8))
    index = rng.randrange(4)
    phases: list[Data] = []
    for _ in range(rng.randint(3, 60)):
        phases.append({"date": iso(when), "phase": PRINCIPAL[index % 4]})
        index += 1
        when += dt.timedelta(days=rng.randint(1, 9))
    return phases


def gen_data(seed: int) -> Data:
    """A valid random calendar: 0-3 feasts, 0-4 events (some closing slots), a moon table that may be empty."""
    rng = random.Random(seed)
    first = dt.date(2025, 1, 1) + dt.timedelta(days=rng.randint(0, 12000))
    feasts = [feast(f"f{i}", gen_when(rng, first)) for i in range(rng.randint(0, 3))]
    events: list[Data] = []
    for i in range(rng.randint(0, 4)):
        ev = event(f"e{i}", gen_when(rng, first), name=f"Event {i}")
        if rng.random() < 0.6:
            ev["village_name"] = f"Village {i}"
        if rng.random() < 0.5:
            ev["hour"] = rng.randint(0, 23)
        if rng.random() < 0.6:
            ev["closes"] = rng.sample(SLOT_NAMES, rng.randint(1, 3))
        events.append(ev)
    return make(iso(first), feasts, events, gen_moon(rng, first))


def gen_command(rng: random.Random, targets: list[str]) -> Command:
    roll = rng.random()
    if roll < 0.3:
        return EndSlot()
    if roll < 0.6:
        return Wait(rng.randint(-1, 7))
    return WaitFor(rng.choice(targets + ["nobody"]))


def play(seed: int, calendar: Calendar, commands: list[Command]) -> list[tuple[State, Command, State | str]]:
    """Live play: (state before, command, state after or the refusal code) for every command."""
    state = new_game(seed, World(calendar))
    out: list[tuple[State, Command, State | str]] = []
    for command in commands:
        try:
            after = apply(state, command, World(calendar))
        except Refused as refused:
            out.append((state, command, refused.reason))
            continue
        out.append((state, command, after))
        state = after
    return out


def random_states(seed: int, calendar: Calendar, targets: list[str], steps: int) -> list[State]:
    """The new game and every state live random play reaches."""
    rng = random.Random(seed * 7 + 1)
    commands = [gen_command(rng, targets) for _ in range(steps)]
    states = [new_game(seed, World(calendar))]
    states += [r[2] for r in play(seed, calendar, commands) if isinstance(r[2], State)]
    return states
