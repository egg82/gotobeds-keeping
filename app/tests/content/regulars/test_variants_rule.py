"""A base and its `variants` (#1109): each member of the group comes only while its own `when` holds and no earlier
member's does, the variants in order and the base last, the rule close's `_first` keeps (`passing/beat_state.py`,
`comes`; `counter/news.py` for opening and request lines). Two variants keyed on independent conditions cover every
case: neither holds, each alone, and both, where the first wins."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.engine import ContentFormatError, World
from gotobeds_app.engine.counter.news import opening_lines, request_lines
from gotobeds_app.engine.passing.beat_state import comes
from tests.content_contract.build import calendar, content, data, entry, line, put
from tests.marsh_contract.build import on

SLEPT = {"slept": "today", "is": ["slept"]}
MADE = {"made": "any", "is": ["made"]}
STATES = {"neither": on(3), "slept": replace(on(3), slept=(3,)), "made": replace(on(3), made=(("tea", 1),)),
          "both": replace(on(3), slept=(3,), made=(("tea", 1),))}
WINNER = {"neither": "base", "slept": "first", "made": "second", "both": "first"}


def _scenes(base_when: Any = None) -> World:
    d = data()
    cast = {"cast": [], "lines": ["shop_says"], "source": "draft"}
    base = {"id": "base", **cast, "variants": ["first", "second"], **({"when": base_when} if base_when else {})}
    d["scenes"] += [{"id": "first", **cast, "when": SLEPT}, {"id": "second", **cast, "when": MADE}, base]
    return World(calendar(), content(d))


@pytest.mark.parametrize("name", STATES)
def test_one_member_of_a_scene_group_comes_and_the_first_that_holds_wins(name: str) -> None:
    world = _scenes()
    assert [s for s in ("first", "second", "base") if comes(STATES[name], world, s)] == [WINNER[name]]


def test_a_base_with_its_own_when_comes_only_while_it_holds() -> None:
    world = _scenes(MADE)
    assert [s for s in ("first", "second", "base") if comes(STATES["neither"], world, s)] == []
    assert [s for s in ("first", "second", "base") if comes(STATES["made"], world, s)] == ["second"]


def _lines(where: str) -> dict[str, Any]:
    d = data()
    lines = ["ann_ask", "ann_plain"] if where == "request" else ["bo_hi"]
    group = {"line": "base_line", "variants": [{"line": "first_line", "when": SLEPT}, {"line": "second_line", "when": MADE}]}
    put(entry(d, "visits", "bo_visit" if where == "opening" else "ann_visit"), (where,), [*lines, group, "after_line"])
    for x in ("base_line", "first_line", "second_line", "after_line"):
        d["lines"].append(line(x, "ann", "Words."))
    return d


@pytest.mark.parametrize("name", STATES)
def test_one_line_of_a_group_is_said_in_the_base_lines_place(name: str) -> None:
    c = content(_lines("opening"))
    visit = next(v for v in c.visits if v.id == "bo_visit")
    assert visit.opening == ("bo_hi", "first_line", "second_line", "base_line", "after_line")
    assert opening_lines(STATES[name], World(calendar(), c), visit) == ("bo_hi", f"{WINNER[name]}_line", "after_line")


@pytest.mark.parametrize("name", STATES)
def test_a_request_group_follows_the_same_rule(name: str) -> None:
    c = content(_lines("request"))
    visit = next(v for v in c.visits if v.id == "ann_visit")
    said = request_lines(STATES[name], World(calendar(), c), visit)
    assert said[:4] == ("ann_ask", "ann_plain", f"{WINNER[name]}_line", "after_line")


def test_the_first_two_request_lines_carry_no_variants() -> None:
    d = data()
    group = {"line": "ann_plain", "variants": [{"line": "bo_hi", "when": SLEPT}]}
    put(entry(d, "visits", "ann_visit"), ("request",), ["ann_ask", group])
    with pytest.raises(ContentFormatError) as e:
        content(d)
    assert (e.value.where, e.value.reason) == ("visits[0].request[1].variants", "bad_value")
