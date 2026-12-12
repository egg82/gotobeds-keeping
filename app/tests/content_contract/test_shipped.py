"""The shipped day-one data (`gotobeds_app/content/data/`) loads and passes every check against the shipped calendar."""
import pytest

from gotobeds_app.content import Library, check_content, load_calendar
from gotobeds_app.services import shipped
from gotobeds_app.engine import Concluded, Slot, picking_days

SOURCES = ("bible", "design", "draft")


@pytest.fixture(scope="module")
def lib() -> Library:
    return shipped()


def test_the_shipped_data_loads_and_checks_against_the_shipped_calendar(lib: Library) -> None:
    assert lib.calendar == picking_days(load_calendar(), lib.content)
    assert check_content(lib.content, lib.calendar, lib.cases) == ()


def test_every_kind_has_entries(lib: Library) -> None:
    c = lib.content
    for kind in (c.villagers, c.ingredients, c.remedies, c.lines, c.visits, c.scenes, c.days.played):
        assert len(kind) >= 1
    assert len(lib.cases) >= 1


def test_every_entry_says_where_it_came_from(lib: Library) -> None:
    c = lib.content
    entries = [*c.villagers, *c.ingredients, *c.remedies, *c.lines, *c.visits, *c.scenes, *c.days.played,
               *c.days.unplaced]
    assert all(e.source in SOURCES for e in entries)


def test_ids_are_unique_within_each_kind_and_the_beats_share_one_namespace(lib: Library) -> None:
    c = lib.content
    for kind in (c.villagers, c.ingredients, c.remedies, c.lines):
        assert len({e.id for e in kind}) == len(kind)
    beats = [*c.visits, *c.scenes]
    assert len({b.id for b in beats}) == len(beats)


def test_every_visit_and_scene_is_placed_exactly_once(lib: Library) -> None:
    c = lib.content
    placed = [b for day in c.days.played for ids in day.beats.values() for b in ids]
    placed += [u.beat for u in c.days.unplaced] + [r.scene for r in c.days.riding] + [v.returns for v in c.visits if v.returns]
    placed += [c.book.opening.scene] if c.book.opening is not None else []
    if c.assessor is not None:
        placed += [s.scene for s in c.assessor.stages] + [x for x in (c.assessor.warning, c.assessor.call) if x]
    if c.figure is not None:
        placed += [c.figure.at_step]
    if c.endings is not None:
        placed += [s for e in c.endings.endings for s in (*e.scenes, *([e.card] if e.card else []))]
        close = c.endings.close
        placed += [s for g in (*close.finale, *close.pool) for s in g.scenes] if close is not None else []
    placed += [x.visit for x in c.customers.pool] if c.customers is not None else []
    assert sorted(placed) == sorted(b.id for b in [*c.visits, *c.scenes])


def test_played_days_run_in_strictly_ascending_order_from_day_one(lib: Library) -> None:
    days = [p.day for p in lib.content.days.played]
    assert days[0] == 1 and days == sorted(set(days))


def test_day_one_opens_with_a_guided_diagnosis_whose_request_is_linked_and_carries_the_yawn(lib: Library) -> None:
    c = lib.content
    first = c.days.played[0].beats[Slot.MORNING][0]
    visit = next(v for v in c.visits if v.id == first)
    assert (visit.kind, visit.guided) == ("diagnosis", True)
    lines = {ln.id: ln for ln in c.lines}
    request = [lines[i] for i in visit.request]
    assert any(s.points_at for ln in request for s in ln.spans)
    assert any(s.cue == "yawn" and s.points_at for ln in request for s in ln.spans)
    assert visit.case in lib.cases


def test_every_trade_offer_is_something_that_villager_trades(lib: Library) -> None:
    c = lib.content
    ingredients = {i.id: i for i in c.ingredients}
    for visit in c.visits:
        for offered in visit.offers:
            assert any(s.kind == "trade" and s.ref == visit.villager for s in ingredients[offered].supplies)


def test_every_shipped_diagnosis_visit_has_exactly_one_case_record(lib: Library) -> None:
    """Counted here rather than left to `missing_record`, which only fires once some record exists."""
    diagnoses = sorted(v.id for v in lib.content.visits if v.kind == "diagnosis")
    recorded = sorted(e.learned.visit for e in lib.content.grimoire.entries if isinstance(e.learned, Concluded))
    assert diagnoses and recorded == diagnoses
