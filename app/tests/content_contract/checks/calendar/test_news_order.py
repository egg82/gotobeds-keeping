"""A villager's dated news candidates run thread and marsh, then feast, then ordinary; a feast whose days all lie inside a
thread's may come first, and a premise line is never compared."""
from typing import Any

from gotobeds_app.content.news.order import check_news_order
from gotobeds_app.engine import Calendar
from gotobeds_app.engine.calendar_parse import calendar_from_data
from gotobeds_app.services import shipped
from tests.calendar_contract.build import feast, make
from tests.content_contract.build import content, data

CAL = calendar_from_data({**make("2000-01-01", feasts=[feast("fest", {"dates": ["2000-01-20"]})]), "seasons": [
    {"id": s, "when": {"each_year": [{"from": f, "to": t}]}} for s, f, t in (
        ("cold", "01-01", "03-31"), ("mild", "04-01", "08-31"), ("warm", "09-01", "12-31"))]})


def dated(tag: str, name: str) -> dict[str, Any]:
    return {"line": name, "when": {"season": "today", "is": ["cold"]}, "tag": tag}


def in_season(season: str, tag: str, name: str) -> dict[str, Any]:
    return {"line": name, "when": {"season": "today", "is": [season]}, "tag": tag}


def undated(tag: str, name: str) -> dict[str, Any]:
    return {"line": name, "when": {"years": "spent", "is": ["plain"]}, "tag": tag}


def window(tag: str, first: int, last: int, name: str = "w") -> dict[str, Any]:
    return {"line": name, "when": {"calendar": "fest", "within": [first, last]}, "tag": tag}


def problems(*news: dict[str, Any], cal: Calendar = CAL) -> list[tuple[str, str]]:
    d = data()
    d["villagers"][1]["news"] = list(news)
    d["days"]["played"] = [{"day": n, "morning": [], "afternoon": [], "night": [], "source": "design"} for n in range(1, 366)]
    return [(p.where, p.reason) for p in check_news_order(content(d), cal)]


def test_thread_then_feast_then_ordinary_passes() -> None:
    feast = window("feast", -3, 0, "f")
    assert problems(dated("marsh", "a"), dated("thread", "b"), feast, dated("ordinary", "c")) == []


def test_a_feast_before_a_thread_or_an_ordinary_before_a_feast_is_named() -> None:
    feast = window("feast", -3, 0, "f")
    assert problems(feast, window("thread", -3, 0, "b")) == [("villagers[1].news[1]", "news_out_of_order")]
    assert problems(dated("ordinary", "c"), feast) == [("villagers[1].news[1]", "news_out_of_order")]


def test_candidates_of_seasons_that_never_meet_are_not_compared() -> None:
    assert problems(in_season("cold", "ordinary", "a"), in_season("mild", "thread", "b")) == []


def test_candidates_that_can_meet_are_still_compared() -> None:
    assert problems(in_season("cold", "ordinary", "a"), in_season("cold", "thread", "b")) == [
        ("villagers[1].news[1]", "news_out_of_order")]
    feast = window("feast", -3, 0, "f")
    assert problems(in_season("cold", "ordinary", "a"), feast) == [("villagers[1].news[1]", "news_out_of_order")]
    assert problems(window("feast", -3, 0, "f"), window("thread", 0, 3, "b")) == [("villagers[1].news[1]", "news_out_of_order")]


def test_an_undated_candidate_is_not_compared() -> None:
    assert problems(dated("ordinary", "c"), undated("thread", "u"), undated("marsh", "m")) == []


def test_a_feast_inside_a_threads_days_may_come_first() -> None:
    assert problems(window("feast", -3, 0, "f"), in_season("cold", "thread", "b")) == []
    assert problems(window("feast", -3, 0, "f"), window("marsh", -5, 2, "m")) == []


def test_a_feast_that_is_not_strictly_inside_a_thread_is_named() -> None:
    bad = [("villagers[1].news[1]", "news_out_of_order")]
    assert problems(window("feast", -3, 0, "harvest_17"), window("thread", 0, 0, "first_eel")) == bad
    assert problems(window("feast", -3, 0, "partial"), window("thread", -1, 5, "b")) == bad
    assert problems(window("feast", -3, 0, "same"), window("thread", -3, 0, "b")) == bad


def test_an_ordinary_line_above_a_feast_is_named_even_when_the_feast_is_inside_a_thread() -> None:
    assert problems(in_season("cold", "ordinary", "o"), window("feast", -3, 0, "f")) == [
        ("villagers[1].news[1]", "news_out_of_order")]


def test_a_premise_line_is_never_compared() -> None:
    assert problems(window("premise", -3, 0, "p"), dated("thread", "b"), dated("ordinary", "c")) == []
    assert problems(dated("thread", "b"), window("premise", -3, 0, "p")) == []


def test_the_shipped_news_keeps_the_order() -> None:
    assert list(check_news_order(shipped().content, shipped().calendar)) == []


def test_a_filler_comes_last_and_an_ordinary_after_one_is_named() -> None:
    assert problems(dated("ordinary", "a"), dated("filler", "b")) == []
    assert problems(dated("filler", "b"), dated("ordinary", "a")) == [("villagers[1].news[1]", "news_out_of_order")]
