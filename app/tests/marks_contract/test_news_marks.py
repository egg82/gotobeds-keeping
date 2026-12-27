"""A news line is a mark when its `when` reads trust, way or years as some of their states (`content/marks`,
`is_mark`), and a reading of an ending is none; which readings count is `test_aggregate_marks.py`'s."""

from gotobeds_app.content.marks import is_mark, mark_news
from gotobeds_app.engine import BANDS, When
from gotobeds_app.services import shipped


def test_a_condition_reading_an_ending_is_no_mark() -> None:
    when = When(None, BANDS[:1], trust="bryony", also=(When(None, ("kept",), ending="wedding"),))
    assert not is_mark(shipped(), when)
    assert not is_mark(shipped(), None)


def test_the_shipped_news_on_years_counts() -> None:
    assert {"hob_early_night", "amos_sit_down"} <= mark_news(shipped())
