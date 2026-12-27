"""The shipped day-one data (`gotobeds_app/content/data/`) loads and passes every check against the shipped calendar."""
import pytest

from gotobeds_app.content import Library, check_content, load_calendar
from gotobeds_app.services import shipped
from gotobeds_app.engine import Concluded

@pytest.fixture(scope="module")
def lib() -> Library:
    return shipped()


def test_the_shipped_data_loads_and_checks_against_the_shipped_calendar(lib: Library) -> None:
    assert lib.calendar == load_calendar()
    assert check_content(lib.content, lib.calendar, lib.cases) == ()


def test_every_shipped_diagnosis_visit_has_exactly_one_case_record(lib: Library) -> None:
    """Counted here rather than left to `missing_record`, which only fires once some record exists."""
    diagnoses = sorted(v.id for v in lib.content.visits if v.kind == "diagnosis")
    recorded = sorted(e.learned.visit for e in lib.content.grimoire.entries if isinstance(e.learned, Concluded))
    assert diagnoses and recorded == diagnoses
