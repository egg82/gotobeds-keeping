"""Sleep and tooth readings come in green (#735): each of the four has a grown green copy with a third feature that
splits its case, pointed at by one new line, and the copy is drawn in green only."""
import pytest

from gotobeds_app.minigames.diagnosis import check_case
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
POOL = LIB.content.customers
assert POOL is not None
ENTRIES = POOL.pool
BY_ID = WORLD.content.visit_by_id
LINES = {line.id: line for line in LIB.content.lines}

NEW_FEATURE = {
    "amos_sleep_day_coming": "lost",
    "hob_tooth_hollow": "taste",
    "amos_tooth_abscess": "taste",
    "josiah_tooth_wind": "taste",
}


@pytest.mark.parametrize("base", NEW_FEATURE)
def test_the_green_copy_is_drawn_in_green_only_and_its_thaw_original_is_left_alone(base: str) -> None:
    [green] = [c for c in ENTRIES if c.visit == base + "_green"]
    [thaw] = [c for c in ENTRIES if c.visit == base]
    assert green.seasons == ("green",) and thaw.seasons in (("thaw",), ("winter", "thaw"))
    assert green.events == thaw.events and green.when == thaw.when


@pytest.mark.parametrize("base", NEW_FEATURE)
def test_the_copy_adds_one_feature_that_a_reading_can_tell_apart_and_one_line_that_points_at_only_it(base: str) -> None:
    visit, plain = BY_ID[base + "_green"], BY_ID[base]
    case, plain_case = LIB.cases[visit.case or ""], LIB.cases[plain.case or ""]
    assert [f.id for f in case.features] == [f.id for f in plain_case.features] + [NEW_FEATURE[base]]
    assert check_case(case).ok
    assert visit.request == plain.request + (base + "_grown",)
    assert visit.again[0] == plain.again[0] == base + "_again"
    points = {(p.kind, p.id) for span in LINES[base + "_grown"].spans for p in span.points_at}
    assert points == {("feature", NEW_FEATURE[base])}


def test_only_the_green_tooth_table_lets_wind_leave_the_cheek_swollen_or_not() -> None:
    for name in ("tooth_hollow", "tooth_abscess", "tooth_wind"):
        wind = next(c for c in LIB.cases[name].conditions if c.id == "wind")
        green = next(c for c in LIB.cases[name + "_green"].conditions if c.id == "wind")
        assert wind.has["swollen"] == "no" and green.has["swollen"] == "either"
