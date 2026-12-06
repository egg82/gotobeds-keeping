"""A diagnosis visit's news is an ordered list of candidates: the first whose `when` holds is said, and the last has none."""
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, World, request_lines, visit_from_data
from tests.marsh_contract.build import calendar, on

STILL = {"hold": "stuck", "is": ["one", "two", "three", "four"]}
VISIT: dict[str, Any] = {"id": "v", "villager": "p", "kind": "diagnosis", "source": "draft", "case": "c", "request": ["ask", "signs"],
                         "on_outcome": {"o": {"meets": "real_problem", "line": "done"}},
                         "news": [{"line": "still", "when": STILL}, {"line": "plain"}]}


def said(day: int, keepings: tuple[int, ...]) -> tuple[str, ...]:
    return request_lines(on(day, keepings), World(calendar()), visit_from_data(VISIT))


def test_the_first_candidate_whose_when_holds_is_said_after_the_request() -> None:
    assert said(14, (10,)) == ("ask", "signs", "still")
    assert said(14, ()) == ("ask", "signs", "plain")


@pytest.mark.parametrize(("news", "where", "reason"), [
    ([], "news", "bad_value"),
    ([{"line": "still", "when": STILL}], "news[0].when", "bad_value"),
    ([{"line": "still"}, {"line": "plain", "when": STILL}], "news[1].when", "bad_value"),
    ([{"line": "plain", "chance": 1}], "news[0].chance", "unknown_field"),
    ([{"when": STILL}, {"line": "plain"}], "news[0].line", "missing_field"),
])
def test_news_is_refused_when_a_visit_could_have_none(news: list[Any], where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as raised:
        visit_from_data({**VISIT, "news": news})
    assert (raised.value.where, raised.value.reason) == (where, reason)


def test_a_visit_with_no_news_says_its_request_alone() -> None:
    bare = {k: v for k, v in VISIT.items() if k != "news"}
    assert request_lines(on(14, (10,)), World(calendar()), visit_from_data(bare)) == ("ask", "signs")
