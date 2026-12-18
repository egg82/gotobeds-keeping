"""A line with a filled span built with nothing to fill it raises where the tests and the sim run, and reads as authored on
a live server."""
import pytest

from gotobeds_app import engine
from gotobeds_app.api.line_views import UnfilledSpan, line_view
from gotobeds_app.services import shipped

WORLD = shipped().world()
START = engine.new_game(1, WORLD)
LINE = "nan_first_case_right"


def test_an_unfilled_span_raises_under_test() -> None:
    with pytest.raises(UnfilledSpan):
        line_view(WORLD.content, LINE, START)
    with pytest.raises(UnfilledSpan):
        line_view(WORLD.content, LINE, START, {"visitor": "Nan"})


def test_a_filled_span_says_its_fill_and_a_live_server_says_the_authored_text_for_none(monkeypatch: pytest.MonkeyPatch) -> None:
    assert line_view(WORLD.content, LINE, START, {"given": "Thyme"}).spans[1].text == "Thyme"
    monkeypatch.delenv("GOTOBEDS_STRICT_FILLS")
    assert line_view(WORLD.content, LINE, START).spans[1].text == "Take this"
