"""A story day placed `after` another that lands on a carter day falls off it when its `after` is broken, and the checks
refuse that: the carter day it leaves is unplayed (`event_day_unplayed`, `content/placement/checks.py`)."""
import json
from dataclasses import replace

from gotobeds_app.content import check_content
from gotobeds_app.content.load import DATA
from gotobeds_app.engine.content import ContentFormatError, days_from_data
from gotobeds_app.services import shipped

LIB = shipped()
RAW = json.loads((DATA / "days.json").read_text(encoding="utf-8"))


def _anchored_afters() -> list[int]:
    """The indexes of the `after` entries whose day the carter holds."""
    carter = next(e for e in LIB.calendar.events if e.played)
    return [i for i, (raw, day) in enumerate(zip(RAW["played"], LIB.content.days.played, strict=True))
            if "after" in raw and carter.when.holds(LIB.calendar.date_of(day.day))]


def test_every_anchored_after_pushed_a_day_late_leaves_its_carter_day_unplayed() -> None:
    found = _anchored_afters()
    assert len(found) >= 5, "the scan found too few anchored `after` entries: days.json changed shape"
    for i in found:
        planted = json.loads(json.dumps(RAW))
        planted["played"][i]["after"]["days"] += 1
        try:
            content = replace(LIB.content, days=days_from_data(planted))
        except ContentFormatError as refused:
            assert refused.reason == "bad_value", "pushed onto a day another entry holds, the days are refused out of order"
            continue
        reasons = {p.reason for p in check_content(content, LIB.calendar, LIB.cases)}
        assert "event_day_unplayed" in reasons, planted["played"][i]["after"]
