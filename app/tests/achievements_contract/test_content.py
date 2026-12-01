"""The `achievements` content kind: its format faults (`engine/content/kinds/achievements.py`) and what `check_achievements`
says of a value that names nothing (`content/grimoire_checks.py`)."""
from dataclasses import replace

import pytest

from gotobeds_app.content import check_achievements
from gotobeds_app.engine import Achievement, ContentFormatError
from gotobeds_app.engine.content.kinds.achievements import achievements_from_data
from gotobeds_app.services import shipped

CONTENT = shipped().content


def _jar(**earned_by: str) -> dict[str, object]:
    return {"id": "j", "title": "T", "label": "L", "earned_by": earned_by, "source": "draft"}


def test_a_jar_parses_its_one_condition():
    [jar] = achievements_from_data([_jar(working="releasing")], "achievements")
    assert (jar.id, jar.title, jar.label, jar.by, jar.of) == ("j", "T", "L", "working", "releasing")
    assert jar.spoiler is False
    [ending] = achievements_from_data([{**_jar(met="request"), "spoiler": True}], "achievements")
    assert ending.spoiler is True


@pytest.mark.parametrize(("data", "where", "reason"), [
    ([_jar(working="releasing", met="request")], "achievements[0].earned_by", "bad_value"),
    ([_jar()], "achievements[0].earned_by", "bad_value"),
    ([_jar(drowned="x")], "achievements[0].earned_by.drowned", "unknown_field"),
    ([_jar(way="")], "achievements[0].earned_by.way", "bad_type"),
    ([_jar(met="request"), _jar(met="request")], "achievements[1].id", "duplicate_id"),
    ([{**_jar(met="request"), "spoiler": "yes"}], "achievements[0].spoiler", "bad_type"),
])
def test_format_faults(data: list[dict[str, object]], where: str, reason: str):
    with pytest.raises(ContentFormatError) as e:
        achievements_from_data(data, "achievements")
    assert (e.value.where, e.value.reason) == (where, reason)


def test_the_shipped_shelf_checks_clean_and_each_unknown_value_is_caught():
    assert CONTENT.achievements and check_achievements(CONTENT) == ()
    bad = (("way", "wilf"), ("named", "wilf"), ("saltcote", "rose"), ("working", "brewing"), ("met", "half"),
           ("ending", "drowned"))
    jars = tuple(Achievement(f"j{i}", "T", "L", by, of, "draft") for i, (by, of) in enumerate(bad))
    found = check_achievements(replace(CONTENT, achievements=jars))
    assert [(p.where, p.reason) for p in found] == [
        (f"achievements[{i}].earned_by.{by}", "unknown_id") for i, (by, _) in enumerate(bad)]


def test_the_saltcote_jar_needs_a_count():
    jar = Achievement("j", "T", "L", "saltcote", "changed", "draft")
    assert check_achievements(replace(CONTENT, achievements=(jar,))) == ()
    assert len(check_achievements(replace(CONTENT, achievements=(jar,), saltcote=None))) == 1
