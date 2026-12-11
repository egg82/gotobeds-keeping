"""The season rule on a villager's own news: from the first season their lines name to the last, each has at least two
`ordinary` lines, and the `marsh` ones never outnumber them."""
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content.load import DATA, ContentCheckError, load_content
from gotobeds_app.content.news.by_season import check_news_seasons
from gotobeds_app.engine.calendar_parse import calendar_from_data
from gotobeds_app.services import shipped
from tests.content_contract.build import content, data
from tests.marsh_contract.build import calendar_data

CAL = calendar_from_data({**calendar_data(), "seasons": [{"id": s, "when": {"each_year": [{"from": f, "to": t}]}} for s, f, t in (
    ("cold", "01-01", "03-31"), ("mild", "04-01", "08-31"), ("warm", "09-01", "12-31"))]})


def line(tag: str, *seasons: str) -> dict[str, Any]:
    return {"line": f"{tag}_{'_'.join(seasons)}", "when": {"season": "today", "is": list(seasons)}, "tag": tag}


def problems(*news: dict[str, Any]) -> list[tuple[str, str]]:
    d = data()
    d["villagers"][1]["news"] = list(news)
    return [(p.where, p.reason) for p in check_news_seasons(content(d), CAL)]


def test_a_season_with_two_ordinary_lines_and_no_more_marsh_passes() -> None:
    assert problems(line("ordinary", "cold"), line("ordinary", "cold"), line("marsh", "cold")) == []


def test_a_season_short_of_ordinary_lines_is_named() -> None:
    assert problems(line("ordinary", "cold"), line("ordinary", "cold", "mild"), line("ordinary", "mild")) == []
    assert problems(line("ordinary", "cold"), line("thread", "cold"), line("thread", "cold", "mild"),
                    line("ordinary", "mild"), line("ordinary", "mild")) == [("villagers[1].news.cold", "too_few_ordinary")]


def test_the_rule_runs_from_the_first_season_named_to_the_last() -> None:
    two = [line("ordinary", "cold"), line("ordinary", "cold"), line("ordinary", "warm"), line("ordinary", "warm")]
    assert problems(*two) == [("villagers[1].news.mild", "too_few_ordinary")]
    assert problems(*two[:2]) == problems(*two[2:]) == []


def test_more_marsh_than_ordinary_is_named_beside_a_short_count() -> None:
    news = [line("ordinary", "cold"), line("ordinary", "cold"), *[line("marsh", "cold") for _ in range(3)]]
    assert problems(*news) == [("villagers[1].news.cold", "marsh_outnumbers_ordinary")]
    assert problems(line("marsh", "cold")) == [("villagers[1].news.cold", "too_few_ordinary"),
                                               ("villagers[1].news.cold", "marsh_outnumbers_ordinary")]


def test_a_line_naming_no_season_counts_toward_none() -> None:
    free = {"line": "free", "when": {"years": "spent", "is": ["plain"]}, "tag": "ordinary"}
    assert problems(free, free) == [], "a villager whose lines name no season is not held to the rule"
    assert problems(line("ordinary", "cold"), free, free) == [("villagers[1].news.cold", "too_few_ordinary")]


def test_the_shipped_news_keeps_the_season_rules() -> None:
    lib = shipped()
    assert list(check_news_seasons(lib.content, lib.calendar)) == []


def test_the_loader_refuses_shipped_news_with_a_season_short_of_ordinary_lines(tmp_path: Path) -> None:
    shutil.copytree(DATA, tmp_path / "data")
    path = tmp_path / "data" / "villagers.json"
    villagers = json.loads(path.read_text())
    hob = next(v for v in villagers if v["id"] == "hob")
    winter = [n["line"] for n in hob["news"] if n["tag"] == "ordinary" and "winter" in json.dumps(n.get("when"))]
    assert len(winter) >= 2
    hob["news"] = [n for n in hob["news"] if n["line"] not in winter[1:]]
    path.write_text(json.dumps(villagers))
    with pytest.raises(ContentCheckError) as raised:
        load_content(tmp_path / "data")
    assert [(p.where.split(".")[-1], p.reason) for p in raised.value.problems if "news." in p.where] == [("winter", "too_few_ordinary")]
