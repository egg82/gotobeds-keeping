"""A line's picture: the `backdrop` it is drawn over, the posts its still `figures` stand at and the `light`, each an
explicit field the parser refuses when it names something the page cannot draw."""
from typing import Any, get_args

import pytest

from gotobeds_app.api.line_views import BackdropName, LightName
from gotobeds_app.engine import ContentFormatError, line_from_data
from gotobeds_app.engine.content.parse_entries import BACKDROPS, LIGHTS

def line(**picture: Any) -> dict[str, Any]:
    return {"id": "a", "speaker": "shop", "mood": "neutral", "source": "draft", "text": "Ebba is at the step.", **picture}


def refused(**picture: Any) -> tuple[str, str]:
    with pytest.raises(ContentFormatError) as e:
        line_from_data(line(**picture), "lines[0]")
    return e.value.where, e.value.reason


def test_a_line_carries_its_backdrop_figures_and_light() -> None:
    got = line_from_data(line(backdrop="step", figures=[0, 3], light="dusk"))
    assert (got.backdrop, got.figures, got.light) == ("step", (0, 3), "dusk")
    bare = line_from_data(line())
    assert (bare.backdrop, bare.figures, bare.light) == (None, (), None)


def test_an_unknown_backdrop_or_light_is_refused() -> None:
    assert line_from_data(line(backdrop="window", light="dawn")).light == "dawn"
    assert refused(backdrop="cellar") == ("lines[0].backdrop", "bad_value")
    assert refused(backdrop="window", light="noon") == ("lines[0].light", "bad_value")


def test_a_figure_stands_only_where_its_backdrop_can_show_one() -> None:
    assert line_from_data(line(backdrop="window", figures=[1, 7])).figures == (1, 7)
    assert refused(backdrop="window", figures=[0]) == ("lines[0].figures[0]", "not_shown")
    assert refused(backdrop="step", figures=[0, 8]) == ("lines[0].figures[1]", "bad_value")
    assert refused(backdrop="front", figures=[1]) == ("lines[0].figures[0]", "not_shown")
    assert refused(backdrop="counter", figures=[1]) == ("lines[0].figures[0]", "not_shown")
    assert refused(backdrop="window", figures=["1"]) == ("lines[0].figures[0]", "bad_type")
    assert refused(backdrop="window", figures=[]) == ("lines[0].figures", "bad_value")


def test_figures_or_a_light_without_a_backdrop_are_refused() -> None:
    assert refused(figures=[1]) == ("lines[0].backdrop", "missing_field")
    assert refused(light="dusk") == ("lines[0].backdrop", "missing_field")


def test_the_api_names_the_same_backdrops_and_lights_as_the_content() -> None:
    assert get_args(BackdropName) == BACKDROPS
    assert get_args(LightName) == LIGHTS
