"""The case format: each kind of bad data that could load as something else is refused at its path with its reason."""
from collections.abc import Callable
from typing import Any

import pytest

from gotobeds_app.minigames.ring import CaseFormatError, case_from_data
from tests.minigames.ring.sample import small_data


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
    (edit(("extra",), 1), "extra", "unknown_field"),
    (edit(("places",), 8), "places", "too_many"),
    (edit(("places",), True), "places", "bad_type"),
    (edit(("charms", 1, "kind"), "bind"), "charms[1].kind", "bad_value"),
    (edit(("charms", 1, "id"), "tooth"), "charms", "duplicate_id"),
    (drop("charms", 0, "names"), "charms[0].names", "missing_field"),
    (edit(("charms", 0, "names"), "nobody"), "charms[0].names", "unknown_id"),
    (edit(("charms", 1, "names"), "kit"), "charms[1].names", "unknown_field"),
    (edit(("charms", 1, "asks"), True), "charms[1].asks", "unknown_field"),
    (edit(("charms", 0, "asks"), "yes"), "charms[0].asks", "bad_type"),
    (edit(("holds",), {"freed": "x"}), "holds.freed", "bad_value"),
    (edit(("guide", "steps", 0, "act", "kind"), "lift"), "guide.steps[0].act.kind", "bad_value"),
    (edit(("guide", "steps", 3, "act", "at"), 0), "guide.steps[3].act.at", "unknown_field"),
    (edit(("guide", "steps", 0, "lights"), [{"kind": "charm", "id": "kit"}]), "guide.steps[0].lights[0].id", "unknown_id"),
]


@pytest.mark.parametrize(("change", "where", "reason"), CASES)
def test_bad_data_is_refused_where_and_why(change: Callable[[dict[str, Any]], None], where: str, reason: str) -> None:
    data = small_data()
    change(data)
    with pytest.raises(CaseFormatError) as e:
        case_from_data(data)
    assert (e.value.where, e.value.reason) == (where, reason)
