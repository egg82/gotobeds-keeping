"""A calendar for the marsh's hold tests: day 1 is Monday 2 February, the post is read on Saturdays (days 6, 13, 20, ...)
and moves by the month's step, January's 1, February's 2, March's 3. The four readings before day one fall on days -22,
-15, -8 and -1 and show 47, 48, 49 and 50."""
from dataclasses import replace
from typing import Any

from gotobeds_app.engine import Calendar, Slot, State, calendar_from_data

STEPS = [1, 2, 3, 4, 5, 6, -1, -2, -3, -4, -5, -6]


def calendar_data(**water: Any) -> dict[str, Any]:
    return {
        "first_day": "2026-02-02", "feasts": [],
        "events": [{"id": "chalk", "name": "The chalk", "when": {"weekdays": ["saturday"]}},
                   {"id": "fair", "name": "The fair", "when": {"each_year": [{"from": "05-01"}]}}],
        "moon": {"source": "test almanac", "phases": []},
        "water": {"read_on": "chalk", "start_inches": 50, "weekly": STEPS, **water},
    }


def calendar(**water: Any) -> Calendar:
    return calendar_from_data(calendar_data(**water))


def on(day: int, keepings: tuple[int, ...] = (), released: tuple[int, ...] = (), forgot: tuple[int, ...] = ()) -> State:
    """A state on `day` with a keeping done on each night of `keepings`, a releasing on each night of `released` (each
    sleeps through the next morning) and a forgetting on each night of `forgot`, recorded in night order."""
    start = State(seed=0, day=day, slot=Slot.NIGHT, hours_left=0, turn=0)
    done = [*((d, "keeping") for d in keepings), *((d, "releasing") for d in released), *((d, "forgetting") for d in forgot)]
    return replace(start, workings=tuple(sorted(done, key=lambda w: w[0])), slept=tuple(d + 1 for d in released))
