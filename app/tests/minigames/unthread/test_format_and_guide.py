"""The releasing case format refuses bad data with a path and a reason, and the guided First allows one action a step."""
from collections.abc import Callable
from typing import Any

import pytest

from gotobeds_app.minigames.ring.unthread import (CaseFormatError, Commit, Plan, Take, allowed, case_from_data,
                                                  check_guide, current_step)
from tests.minigames.unthread.sample import charm, first, first_data


def test_the_sample_parses_with_its_guide() -> None:
    case = first()
    assert [c.id for c in case.charms] == ["thread", "brass", "grass", "lead", "feather"]
    assert case.frees == ("supper",) and case.hours == 1 and not case.partial
    assert case.guide is not None and case.guide.steps[0].act == Take("lead")


DROP = object()
CHARMS = first_data()["charms"]


@pytest.mark.parametrize(("path", "value", "where", "reason"), [
    (("frees",), DROP, "frees", "missing_field"),
    (("extra",), 1, "extra", "unknown_field"),
    (("frees",), [], "frees", "too_few"),
    (("frees",), ["nobody"], "frees[0]", "unknown_id"),
    (("frees",), ["supper", "supper"], "frees", "duplicate_id"),
    (("hours",), 0, "hours", "too_few"),
    (("hours",), 6, "hours", "too_many"),
    (("charms",), CHARMS[:1], "charms", "too_few"),
    (("charms",), [charm(f"c{i}", "lead") for i in range(11)], "charms", "too_many"),
    (("charms",), [*CHARMS, charm("lead", "lead")], "charms", "duplicate_id"),
    (("guide", "steps", 0, "act", "charm"), "nope", "guide.steps[0].act.charm", "unknown_id"),
    (("guide", "steps", 0, "act", "kind"), "place", "guide.steps[0].act.kind", "bad_value"),
    (("guide", "done"), "", "guide.done", "bad_type"),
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


def test_each_step_allows_only_its_own_action() -> None:
    case = first()
    assert case.guide is not None
    take_step, commit_step = case.guide.steps
    assert current_step(case.guide, Plan(())) == take_step
    assert allowed(case.guide, Plan(()), Take("lead"))
    assert not allowed(case.guide, Plan(()), Take("thread")) and not allowed(case.guide, Plan(()), Commit())
    assert current_step(case.guide, Plan(("lead",))) == commit_step
    assert allowed(case.guide, Plan(("lead",)), Commit())
    assert current_step(case.guide, Plan(("thread",))) == take_step  # off the script: back to the take it skipped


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
