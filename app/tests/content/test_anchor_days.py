"""Every day the carter comes before the ending day is a played day in the shipped `days.json` (docs/decisions/days.md,
"Every played day is worth playing"; #828)."""
import pytest

from gotobeds_app.services import shipped


@pytest.mark.xfail(strict=True, reason="#828: break days still stand in for the Tuesday and Friday anchor days")
def test_every_carter_day_before_the_ending_is_played() -> None:
    lib = shipped()
    assert lib.content.endings is not None
    played = {d.day for d in lib.content.days.played}
    carter = [d for d in range(1, lib.content.endings.day) if any(e.id == "carter" for e in lib.calendar.facts(d).events)]
    assert len(carter) > 70, "the scan found too few carter days: the calendar's shape changed"
    assert [d for d in carter if d not in played] == []
