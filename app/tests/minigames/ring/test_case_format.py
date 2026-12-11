"""The case format: a sound case parses whole, and each kind of bad data is refused at its path with its reason."""
from collections.abc import Callable
from typing import Any

import pytest

from gotobeds_app.minigames.ring import CaseFormatError, Commit, Piece, Place, case_from_data
from tests.minigames.ring.sample import small_data


def test_a_sound_case_parses_every_field() -> None:
    case = case_from_data(small_data())
    assert (case.id, case.places, case.goal, dict(case.holds)) == ("small", 3, "kit", {"fast": "kept"})
    tooth = case.charm("tooth")
    assert (tooth.kind, tooth.names, tooth.asks) == ("name", "kit", False)
    assert case.charm("bit").names is None and case.charm("bit").asks is False
    assert case.guide is not None and len(case.guide.steps) == 4 and case.guide.done == "d"
    assert case.guide.steps[0].act == Place("tooth", 0) and case.guide.steps[-1].act == Commit()
    assert case.guide.steps[0].lights == (Piece("subject", "kit"),)


def test_the_guide_is_optional() -> None:
    data = small_data()
    del data["guide"]
    assert case_from_data(data).guide is None


def test_the_goal_line_is_optional_and_read_as_written() -> None:
    assert case_from_data(small_data()).goal_line is None
    data = small_data()
    data["goal_line"] = "Tie it to the post."
    assert case_from_data(data).goal_line == "Tie it to the post."


def edit(path: tuple[Any, ...], value: Any) -> Callable[[dict[str, Any]], None]:
    def go(d: dict[str, Any]) -> None:
        node: Any = d
        for p in path[:-1]:
            node = node[p]
        node[path[-1]] = value
    return go


def drop(*path: Any) -> Callable[[dict[str, Any]], None]:
    def go(d: dict[str, Any]) -> None:
        node: Any = d
        for p in path[:-1]:
            node = node[p]
        del node[path[-1]]
    return go


CASES: list[tuple[Callable[[dict[str, Any]], None], str, str]] = [
    (drop("goal"), "goal", "missing_field"),
    (edit(("extra",), 1), "extra", "unknown_field"),
    (edit(("cost",), {"years": 1}), "cost", "unknown_field"),
    (edit(("places",), 1), "places", "too_few"),
    (edit(("places",), 8), "places", "too_many"),
    (edit(("places",), True), "places", "bad_type"),
    (edit(("places",), 5), "charms", "too_few"),
    (edit(("charms", 1, "kind"), "bind"), "charms[1].kind", "bad_value"),
    (edit(("charms", 1, "id"), "tooth"), "charms", "duplicate_id"),
    (drop("charms", 0, "names"), "charms[0].names", "missing_field"),
    (edit(("charms", 0, "names"), "nobody"), "charms[0].names", "unknown_id"),
    (edit(("charms", 1, "names"), "kit"), "charms[1].names", "unknown_field"),
    (edit(("charms", 1, "asks"), True), "charms[1].asks", "unknown_field"),
    (edit(("charms", 0, "asks"), "yes"), "charms[0].asks", "bad_type"),
    (edit(("subjects",), []), "subjects", "too_few"),
    (edit(("goal",), "nobody"), "goal", "unknown_id"),
    (edit(("goal_line",), ""), "goal_line", "bad_type"),
    (edit(("holds",), {}), "holds", "too_few"),
    (edit(("holds",), {"freed": "x"}), "holds.freed", "bad_value"),
    (edit(("holds",), {"fast": ""}), "holds.fast", "bad_type"),
    (edit(("guide", "steps"), []), "guide.steps", "too_few"),
    (edit(("guide", "done"), ""), "guide.done", "bad_type"),
    (edit(("guide", "steps", 0, "act", "charm"), "nope"), "guide.steps[0].act.charm", "unknown_id"),
    (edit(("guide", "steps", 0, "act", "kind"), "lift"), "guide.steps[0].act.kind", "bad_value"),
    (edit(("guide", "steps", 3, "act", "at"), 0), "guide.steps[3].act.at", "unknown_field"),
    (edit(("guide", "steps", 0, "lights"), [{"kind": "charm", "id": "kit"}]), "guide.steps[0].lights[0].id", "unknown_id"),
    (drop("guide", "steps", 0, "why"), "guide.steps[0].why", "missing_field"),
]


@pytest.mark.parametrize(("change", "where", "reason"), CASES)
def test_bad_data_is_refused_where_and_why(change: Callable[[dict[str, Any]], None], where: str, reason: str) -> None:
    data = small_data()
    change(data)
    with pytest.raises(CaseFormatError) as e:
        case_from_data(data)
    assert (e.value.where, e.value.reason) == (where, reason)
