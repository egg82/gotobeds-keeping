"""A news line is a mark when its `when` reads trust, way or years as some of their states (`content/marks`,
`is_news_mark`): each kind counts as one while the plain mark check misses it, naming every state is no mark, and a
reading of an ending is none."""
import pytest

from gotobeds_app.content.marks import is_mark, is_news_mark, mark_news
from gotobeds_app.engine import BANDS, WAY_STATES, YEARS_BANDS, YEARS_LEFT, When
from gotobeds_app.services import shipped

SPENT = tuple(band for band, _ in YEARS_BANDS)

SOME = {
    "trust": When(None, BANDS[:1], trust="bryony"),
    "way": When(None, WAY_STATES[1:], way="bryony"),
    "years spent": When(None, SPENT[1:], years="spent"),
    "years left": When(None, YEARS_LEFT[:1], years="left"),
}
ALL = {
    "trust": When(None, BANDS, trust="bryony"),
    "way": When(None, WAY_STATES, way="bryony"),
    "years spent": When(None, SPENT, years="spent"),
    "years left": When(None, YEARS_LEFT, years="left"),
}


@pytest.mark.parametrize("kind", SOME)
def test_some_of_a_readings_states_is_a_news_mark_the_plain_check_misses(kind: str) -> None:
    lib = shipped()
    assert not is_mark(lib, SOME[kind])
    assert is_news_mark(lib, SOME[kind])


@pytest.mark.parametrize("kind", ALL)
def test_every_state_of_a_reading_is_no_mark(kind: str) -> None:
    assert not is_news_mark(shipped(), ALL[kind])


def test_a_condition_reading_an_ending_is_no_news_mark() -> None:
    when = When(None, BANDS[:1], trust="bryony", also=(When(None, ("kept",), ending="wedding"),))
    assert not is_news_mark(shipped(), when)
    assert not is_news_mark(shipped(), None)


def test_the_shipped_news_on_years_counts() -> None:
    assert {"hob_early_night", "amos_sit_down"} <= mark_news(shipped())
