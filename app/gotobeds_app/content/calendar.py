"""The calendar data file (`calendar.json`, format in `engine/calendar_parse.py`) and its loader.

Everything in it is placeholder until the owner confirms it: the first day (Monday 2 February, Candlemas, in a year
that only lays out the weekdays), the village's day names and the fixed events. The April count has no date in the
sources yet and is left out. Moon dates come from the source named in the file and cover 2026 to 2028; past them the
moon is unknown. Changing this file changes what a saved log replays to, so a date that moves must be a change the
whole build ships."""

import json
from pathlib import Path

from ..engine import Calendar, calendar_from_data

PATH = Path(__file__).with_name("calendar.json")


def load_calendar(path: Path = PATH) -> Calendar:
    """The calendar in `path`; `engine.CalendarFormatError` when it is malformed."""
    return calendar_from_data(json.loads(path.read_text(encoding="utf-8")))
