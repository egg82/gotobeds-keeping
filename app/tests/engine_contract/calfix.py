"""A small calendar to test against, in the data format: day 1 is Monday 2 February; the dates are chosen so each
rule has a known answer. Build variants with `data(**changes)`."""
import copy
from typing import Any

from gotobeds_app import engine

BASE: dict[str, Any] = {
    "first_day": "2026-02-02",
    "feasts": [
        {"id": "candlemas", "name": "Candlemas", "when": {"each_year": [{"from": "02-02"}]}},
        {"id": "plough_monday", "name": "Plough Monday", "when": {"dates": ["2027-01-11"]}},
        {"id": "lady_day", "name": "Lady Day", "when": {"each_year": [{"from": "03-25"}]}},
    ],
    "events": [
        {"id": "carter", "name": "The carter", "village_name": "Carter", "when": {"weekdays": ["tuesday", "friday"]}},
        {"id": "cobb", "name": "Mr Cobb", "village_name": "Mr Cobb", "hour": 10, "when": {"weekdays": ["thursday"]}},
        {"id": "quiet", "name": "A quiet thing", "when": {"weekdays": ["saturday"]}},
        {"id": "nine_nights", "name": "The nine nights", "closes": ["night"],
         "when": {"each_year": [{"from": "03-16", "to": "03-24"}]}},
        {"id": "fair", "name": "The fair", "when": {"each_year": [{"from": "05-01"}]}},
    ],
    "moon": {"source": "test", "phases": [
        {"date": "2026-02-01", "phase": "full"}, {"date": "2026-02-09", "phase": "last_quarter"},
        {"date": "2026-02-17", "phase": "new"}, {"date": "2026-02-24", "phase": "first_quarter"},
        {"date": "2026-03-03", "phase": "full"},
    ]},
}

DAY_OF = {"mar16": 43, "mar25": 52, "may1": 89}
"""Game days of dates in 2026 (1 is 2 February)."""


def data(**changes: Any) -> dict[str, Any]:
    out = copy.deepcopy(BASE)
    out.update(copy.deepcopy(changes))
    return out


def calendar(**changes: Any) -> engine.Calendar:
    return engine.calendar_from_data(data(**changes))
