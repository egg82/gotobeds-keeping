"""An opening line may carry the same `when` a scene does (`engine/content/parse_visits.py`): the line is said only while it
holds, an entry with none is always said, the content checks treat it as a scene's, and the lines a visit can say still
count it."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import check_whens
from gotobeds_app.engine import ContentFormatError, World
from tests.content_contract.build import calendar, content, data, entry, listing, put
from tests.marsh_contract.build import on

SLEPT = {"slept": "today", "is": ["slept"]}


def _opening(when: Any) -> dict[str, Any]:
    d = data()
    put(entry(d, "visits", "bo_visit"), ("opening",), ["bo_hi", {"line": "ann_plain", "when": when}])
    return d


@pytest.mark.xfail(strict=True, reason="#797: an opening carries no when yet")
def test_an_opening_entry_with_a_when_parses_beside_a_plain_one() -> None:
    visit = next(v for v in content(_opening(SLEPT)).visits if v.id == "bo_visit")
    assert visit.opening == ("bo_hi", "ann_plain")
    assert [w is not None for w in visit.opening_when] == [False, True]
    assert visit.lines[:2] == ("bo_hi", "ann_plain")


@pytest.mark.xfail(strict=True, reason="#797: an opening carries no when yet")
def test_the_lines_an_opening_says_follow_its_whens() -> None:
    from gotobeds_app.engine.counter.opening import opening_lines

    c = content(_opening(SLEPT))
    visit = next(v for v in c.visits if v.id == "bo_visit")
    world = World(calendar(), c)
    awake, slept = on(3), replace(on(3), slept=(3,))
    assert opening_lines(awake, world, visit) == ("bo_hi",)
    assert opening_lines(slept, world, visit) == ("bo_hi", "ann_plain")


@pytest.mark.parametrize(("when", "where", "reason"), [
    ({"slept": "today", "is": ["slept"], "nope": 1}, "visits[1].opening[1].when.nope", "unknown_field"),
    ({"nope": "x", "is": ["a"]}, "visits[1].opening[1].when", "conflicting_fields"),
])
@pytest.mark.xfail(strict=True, reason="#797: an opening carries no when yet")
def test_an_opening_when_fails_as_a_scenes_does(when: Any, where: str, reason: str) -> None:
    with pytest.raises(ContentFormatError) as e:
        content(_opening(when))
    assert (e.value.where, e.value.reason) == (where, reason)


@pytest.mark.xfail(strict=True, reason="#797: an opening carries no when yet")
def test_an_opening_when_is_checked_as_a_scenes_is() -> None:
    found = [(p.where, p.reason) for p in check_whens(content(_opening({"beat": "ann_visit", "is": ["no_such_state"]})), {})]
    assert found == [("visits[1].opening[1].when.is[0]", "unknown_state")]
    assert ("visits[1].opening[1].when.beat", "unknown_id", ()) in listing(_opening({"beat": "no_such_beat", "is": ["unmet"]}))
