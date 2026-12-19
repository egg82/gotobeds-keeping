"""Amos's news says he took the first honey; the visit where he brings it is the first take (days.json), so the news waits
until after that day."""
import json
from pathlib import Path
from datetime import date

from gotobeds_app.content import load_calendar

DATA = Path(__file__).resolve().parents[3] / "gotobeds_app" / "content" / "data"

CAL = load_calendar()


def test_the_news_of_the_first_honey_waits_for_the_day_he_brings_it() -> None:
    days = json.loads((DATA / "days.json").read_text())
    brought = next(d["day"] for d in days["played"] if "amos_honey_first" in d.get("morning", []))
    may_day = (date(2026, 5, 1) - CAL.first_day).days + 1
    villagers = json.loads((DATA / "villagers.json").read_text())
    news = next(n for v in villagers for n in v.get("news", []) if n["line"] == "amos_news_green_9")
    assert brought - may_day < news["when"]["within"][0]
