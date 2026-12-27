"""The releasing case format refuses bad data with a path and a reason, and each way a guide can be unsound."""
from collections.abc import Callable
from typing import Any

import pytest

from gotobeds_app.minigames.ring.unthread import CaseFormatError, case_from_data, check_guide
from tests.minigames.unthread.sample import charm, first_data


DROP = object()
CHARMS = first_data()["charms"]


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    (("extra",), 1, "extra", "unknown_field"),
    (("frees",), ["supper", "supper"], "frees", "duplicate_id"),
    (("hours",), 0, "hours", "too_few"),
    (("hours",), 6, "hours", "too_many"),
    (("charms",), [charm(f"c{i}", "lead") for i in range(11)], "charms", "too_many"),
    (("charms",), [*CHARMS, charm("lead", "lead")], "charms", "duplicate_id"),
    (("guide", "steps", 0, "act", "kind"), "place", "guide.steps[0].act.kind", "bad_value"),
])
def test_bad_data_is_refused_where_it_is(path: tuple[Any, ...], value: object, where: str, reason: str) -> None:
    data = first_data()
    node: Any = data
    for p in path[:-1]:
        node = node[p]
    if value is DROP:
        del node[path[-1]]
    else:
        node[path[-1]] = value
    with pytest.raises(CaseFormatError) as bad:
        case_from_data(data)
    assert (bad.value.where, bad.value.reason) == (where, reason)


def test_guide_failures() -> None:
    def check(edit: Callable[[list[Any]], object]) -> tuple[str, ...]:
        data = first_data()
        edit(data["guide"]["steps"])
        case = case_from_data(data)
        assert case.guide is not None
        return check_guide(case, case.guide)
    assert check(lambda s: None) == ()
    assert check(lambda s: s.reverse()) == ("guide_commit_not_last",)
    assert check(lambda s: s.pop()) == ("guide_commit_not_last",)
    assert check(lambda s: s.insert(1, {"act": {"kind": "take", "charm": "grass"}, "lights": [], "do": "d", "why": "w"})) \
        == ("guide_refused",)
    assert check(lambda s: s[0]["act"].update(charm="brass")) == ("guide_unreleased",)
