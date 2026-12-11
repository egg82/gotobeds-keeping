"""A diagnosis visit's news is an ordered list of candidates: the first unsaid one whose `when` holds is said, and a visit
whose candidates all wait or are said says none."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, World, request_lines, visit_from_data
from tests.marsh_contract.build import calendar, on

STILL = {"hold": "stuck", "is": ["one", "two", "three", "four"]}
VISIT: dict[str, Any] = {"id": "v", "villager": "p", "kind": "diagnosis", "source": "draft", "case": "c", "request": ["ask", "signs"],
                         "on_outcome": {"o": {"meets": "real_problem", "line": "done"}},
                         "news": [{"line": "still", "when": STILL}, {"line": "plain"}]}


def said(day: int, keepings: tuple[int, ...], before: tuple[tuple[str, str, int], ...] = ()) -> tuple[str, ...]:
    return request_lines(replace(on(day, keepings), said=before), World(calendar()), visit_from_data(VISIT))


def test_the_first_candidate_whose_when_holds_is_said_after_the_request() -> None:
    assert said(14, (10,)) == ("ask", "signs", "still")
    assert said(14, ()) == ("ask", "signs", "plain")


@pytest.mark.parametrize(("news", "where", "reason"), [
    ([], "news", "bad_value"),
    ([{"line": "plain", "chance": 1}], "news[0].chance", "unknown_field"),
    ([{"when": STILL}, {"line": "plain"}], "news[0].line", "missing_field"),
])
def test_malformed_news_is_refused(news: list[Any], where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as raised:
        visit_from_data({**VISIT, "news": news})
    assert (raised.value.where, raised.value.reason) == (where, reason)


def test_a_visit_whose_candidates_all_wait_says_no_news() -> None:
    waits = visit_from_data({**VISIT, "news": [{"line": "still", "when": STILL}]})
    assert request_lines(on(14, ()), World(calendar()), waits) == ("ask", "signs")
    assert request_lines(on(14, (10,)), World(calendar()), waits) == ("ask", "signs", "still")


def test_a_visit_with_no_news_says_its_request_alone() -> None:
    bare = {k: v for k, v in VISIT.items() if k != "news"}
    assert request_lines(on(14, (10,)), World(calendar()), visit_from_data(bare)) == ("ask", "signs")


def test_a_candidate_with_a_when_is_said_once_a_save_and_the_fallback_repeats() -> None:
    assert said(14, (10,)) == ("ask", "signs", "still")
    assert said(14, (10,), (("other", "still", 14),)) == ("ask", "signs", "plain"), "a line another visit said is skipped"
    assert said(14, (10,), (("other", "plain", 14),)) == ("ask", "signs", "still"), "the fallback is never counted as said"
    assert said(14, (), (("other", "still", 14),)) == said(14, (), (("again", "still", 14),)) == ("ask", "signs", "plain")


def test_a_visit_keeps_the_line_it_said_while_it_is_at_the_counter() -> None:
    assert said(14, (10,), (("v", "still", 14),)) == ("ask", "signs", "still")
    assert said(14, (), (("v", "still", 14),)) == ("ask", "signs", "still"), "the visit keeps it though the week moved"
    assert said(14, (10,), (("v", "gone", 14),)) == ("ask", "signs", "still"), "a line no candidate offers is not kept"
