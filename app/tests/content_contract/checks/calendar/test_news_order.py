"""A villager's dated news candidates run thread and marsh, then feast, then ordinary."""
from typing import Any

from gotobeds_app.content.news.order import check_news_order
from gotobeds_app.services import shipped
from tests.content_contract.build import content, data


def dated(tag: str, name: str) -> dict[str, Any]:
    return {"line": name, "when": {"season": "today", "is": ["cold"]}, "tag": tag}


def in_season(season: str, tag: str, name: str) -> dict[str, Any]:
    return {"line": name, "when": {"season": "today", "is": [season]}, "tag": tag}


def undated(tag: str, name: str) -> dict[str, Any]:
    return {"line": name, "when": {"years": "spent", "is": ["plain"]}, "tag": tag}


def problems(*news: dict[str, Any]) -> list[tuple[str, str]]:
    d = data()
    d["villagers"][1]["news"] = list(news)
    return [(p.where, p.reason) for p in check_news_order(content(d))]


def test_thread_then_feast_then_ordinary_passes() -> None:
    feast = {"line": "f", "when": {"calendar": "fest", "within": [-3, 0]}, "tag": "feast"}
    assert problems(dated("marsh", "a"), dated("thread", "b"), feast, dated("ordinary", "c")) == []


def test_a_feast_before_a_thread_or_an_ordinary_before_a_feast_is_named() -> None:
    feast = {"line": "f", "when": {"calendar": "fest", "within": [-3, 0]}, "tag": "feast"}
    assert problems(feast, dated("thread", "b")) == [("villagers[1].news[1]", "news_out_of_order")]
    assert problems(dated("ordinary", "c"), feast) == [("villagers[1].news[1]", "news_out_of_order")]


def test_candidates_of_seasons_that_never_meet_are_not_compared() -> None:
    assert problems(in_season("winter", "ordinary", "a"), in_season("green", "thread", "b")) == []


def test_candidates_that_can_meet_are_still_compared() -> None:
    assert problems(in_season("winter", "ordinary", "a"), in_season("winter", "thread", "b")) == [
        ("villagers[1].news[1]", "news_out_of_order")]
    feast = {"line": "f", "when": {"calendar": "fest", "within": [-3, 0]}, "tag": "feast"}
    assert problems(in_season("winter", "ordinary", "a"), feast) == [("villagers[1].news[1]", "news_out_of_order")]
    assert problems(feast, in_season("winter", "thread", "b")) == [
        ("villagers[1].news[1]", "news_out_of_order")]


def test_an_undated_candidate_is_not_compared() -> None:
    assert problems(dated("ordinary", "c"), undated("thread", "u"), undated("marsh", "m")) == []


def test_the_shipped_news_keeps_the_order() -> None:
    assert list(check_news_order(shipped().content)) == []


def test_a_filler_comes_last_and_an_ordinary_after_one_is_named() -> None:
    assert problems(dated("ordinary", "a"), dated("filler", "b")) == []
    assert problems(dated("filler", "b"), dated("ordinary", "a")) == [("villagers[1].news[1]", "news_out_of_order")]
