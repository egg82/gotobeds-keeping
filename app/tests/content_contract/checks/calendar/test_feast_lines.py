"""Each regular with news carries a feast line: a candidate tagged `feast` that waits on a `calendar` window."""
import json
import shutil
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content.load import DATA, ContentCheckError, load_content
from gotobeds_app.content.news.feast_lines import check_feast_lines
from gotobeds_app.services import shipped
from tests.content_contract.build import content, data

FEAST = {"line": "feast_line", "when": {"calendar": "fest", "within": [-3, 0]}, "tag": "feast"}
SEASONAL = {"line": "season_line", "when": {"season": "today", "is": ["cold"]}, "tag": "ordinary"}


def problems(*news: dict[str, Any]) -> list[tuple[str, str]]:
    d = data()
    d["villagers"][1]["news"] = list(news)
    return [(p.where, p.reason) for p in check_feast_lines(content(d))]


def test_a_villager_with_a_feast_line_on_a_calendar_window_passes() -> None:
    assert problems(SEASONAL, FEAST) == []


def test_a_villager_with_news_and_no_feast_line_is_named() -> None:
    assert problems(SEASONAL) == [("villagers[1].news", "no_feast_line")]


def test_a_feast_tag_on_a_line_that_waits_on_no_calendar_window_does_not_count() -> None:
    assert problems({**FEAST, "when": {"season": "today", "is": ["cold"]}}) == [("villagers[1].news", "no_feast_line")]
    assert problems({**FEAST, "tag": "ordinary"}) == [("villagers[1].news", "no_feast_line")]


def test_a_feast_line_that_also_waits_on_a_beat_counts() -> None:
    beat = {"beat": "a_beat", "is": ["seen"]}
    assert problems({**FEAST, "when": [FEAST["when"], beat]}) == []


def test_a_villager_with_no_news_is_not_held_to_it() -> None:
    d = data()
    d["villagers"][1].pop("news", None)
    assert list(check_feast_lines(content(d))) == []


def test_the_shipped_regulars_each_carry_a_feast_line() -> None:
    lib = shipped()
    assert [v.id for v in lib.content.villagers if v.news] and list(check_feast_lines(lib.content)) == []


def test_the_loader_refuses_shipped_news_with_a_regular_short_of_a_feast_line(tmp_path: Path) -> None:
    shutil.copytree(DATA, tmp_path / "data")
    path = tmp_path / "data" / "villagers.json"
    villagers = json.loads(path.read_text())
    wilf = next(v for v in villagers if v["id"] == "wilf")
    wilf["news"] = [n for n in wilf["news"] if n["tag"] != "feast"]
    path.write_text(json.dumps(villagers))
    with pytest.raises(ContentCheckError) as raised:
        load_content(tmp_path / "data")
    assert [p.reason for p in raised.value.problems if p.where.endswith(".news")] == ["no_feast_line"]
