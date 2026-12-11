"""A pool line never names a weekday it can be said on (`content/weekday_lines/checks.py`): the shipped content is
sound, and each fault is found when planted on a line a pool visit or a villager's news says."""
from dataclasses import replace

import pytest

from gotobeds_app.content.weekday_lines.checks import check_weekday_lines
from gotobeds_app.engine import Content
from gotobeds_app.engine.content.error import ContentFormatError
from gotobeds_app.engine.content.parse_entries import line_from_data
from gotobeds_app.services import shipped

LIB = shipped()
C = LIB.content


def problems(content: Content = C) -> list[tuple[str, str, tuple[str, ...]]]:
    return [(p.where, p.reason, p.detail) for p in check_weekday_lines(content, LIB.calendar)]


def planted(line_id: str, *weekdays: str):
    """The shipped content with `line_id` declaring `weekdays`."""
    lines = tuple(replace(x, names_weekday=weekdays) if x.id == line_id else x for x in C.lines)
    return replace(C, lines=lines), next(i for i, x in enumerate(C.lines) if x.id == line_id)


def test_the_shipped_pool_lines_are_sound():
    assert problems() == []
    assert sum(1 for x in C.lines if x.names_weekday) >= 10  # the check had lines to read


def test_a_pool_visit_line_declaring_a_play_day_is_found():
    pool = C.visit_by_id["wilf_hands_festered_thumb"]
    content, at = planted(pool.request[1], "friday")
    assert problems(content) == [(f"lines[{at}].names_weekday", "pool_line_names_play_day", ("friday",))]


def test_a_weekday_no_pool_day_falls_on_is_let_through():
    content, _ = planted(C.visit_by_id["wilf_hands_festered_thumb"].request[1], "saturday")
    assert problems(content) == []


def test_a_season_that_plays_no_such_weekday_is_let_through():
    harvest = C.visit_by_id["amos_ache_sprain_harvest"]
    content, _ = planted(harvest.request[2], "thursday")  # harvest customers come on Tuesdays and Fridays only
    assert problems(content) == []


def test_a_villager_news_line_declaring_a_play_day_is_found():
    news = next(v for v in C.villagers if v.id == "amos").news[0].line
    content, at = planted(news, "tuesday")
    assert problems(content) == [(f"lines[{at}].names_weekday", "pool_line_names_play_day", ("tuesday",))]


def test_a_story_line_is_not_a_pool_line():
    story = C.visit_by_id["jory_knocks"].request[0]
    content, _ = planted(story, "friday")
    assert problems(content) == []


def test_a_line_declares_only_weekdays():
    data = {"id": "x", "speaker": "shop", "mood": "neutral", "source": "draft", "text": "t"}
    assert line_from_data({**data, "names_weekday": ["friday"]}).names_weekday == ("friday",)
    for bad in (["fryday"], [], "friday"):
        with pytest.raises(ContentFormatError):
            line_from_data({**data, "names_weekday": bad})
