"""`ceilings.json`: each working's piece count is checked at load against its ceiling. A case over it is refused at its
path unless held at that count; a held line must come off the moment its case is at or under the ceiling."""
from dataclasses import replace
from typing import Any

import pytest

from gotobeds_app.content import ContentCheckError, load_content
from gotobeds_app.content.ceilings import check_ceilings, checks, shipped
from gotobeds_app.content.load import Library

LIB = load_content()


def check(lib: Library = LIB, data: dict[str, Any] | None = None) -> list[tuple[str, str]]:
    found = check_ceilings(lib.content, lib.cases, lib.callings, lib.threadings, lib.unthreadings, lib.forgettings, data)
    return [(p.where, p.reason) for p in found]


def padded[T](items: tuple[T, ...], to: int) -> tuple[T, ...]:
    return items + items[-1:] * (to - len(items))


def test_the_shipped_content_is_within_its_ceilings_or_held() -> None:
    assert check() == []


def test_every_held_line_names_a_shipped_case() -> None:
    shipped_ids = {"diagnosis": LIB.cases, "bottle": LIB.callings, "threading": LIB.threadings,
                   "unthreading": LIB.unthreadings, "forgetting": LIB.forgettings}
    assert shipped()["held"]
    assert all(h["case"] in shipped_ids[h["working"]] and isinstance(h["issue"], int) for h in shipped()["held"])


def refused(**tables: Any) -> list[tuple[str, str]]:
    return check(replace(LIB, **tables))


def test_a_diagnosis_case_over_its_ceiling_is_refused_at_its_path() -> None:
    key, case = next(iter(LIB.cases.items()))
    planted = replace(case, features=padded(case.features, shipped()["ceilings"]["diagnosis"] + 1))
    assert refused(cases={**LIB.cases, key: planted}) == [(f"cases.{key}", "over_ceiling")]


def test_a_bottle_case_over_its_ceiling_is_refused_at_its_path() -> None:
    key, calling = next(iter(LIB.callings.items()))
    items = padded(calling.case.items, shipped()["ceilings"]["bottle"] + 1)
    planted = replace(calling, case=replace(calling.case, items=items))
    assert refused(callings={**LIB.callings, key: planted}) == [(f"callings.{key}", "over_ceiling")]


def test_a_threading_case_over_its_ceiling_is_refused_at_its_path() -> None:
    key, case = next(iter(LIB.threadings.items()))
    planted = replace(case, charms=padded(case.charms, shipped()["ceilings"]["threading"] + 1))
    assert refused(threadings={**LIB.threadings, key: planted}) == [(f"threadings.{key}", "over_ceiling")]


def test_a_forgetting_case_over_its_ceiling_is_refused_at_its_path() -> None:
    key, case = next(iter(LIB.forgettings.items()))
    planted = replace(case, herbs=padded(case.herbs, shipped()["ceilings"]["forgetting"] + 1))
    assert refused(forgettings={**LIB.forgettings, key: planted}) == [(f"forgettings.{key}", "over_ceiling")]


def test_a_releasing_with_more_charms_in_play_than_the_ceiling_is_refused() -> None:
    lowered = {**shipped(), "ceilings": {**shipped()["ceilings"], "unthreading": 4}}
    found = check(data=lowered)
    assert ("unthreadings.sedge_ferry_release", "over_ceiling") in found
    assert ("unthreadings.gran_undone", "over_ceiling") not in found


def test_a_held_case_over_its_held_count_is_refused() -> None:
    grown = {**shipped(), "held": [{**h, "in_play": 8} for h in shipped()["held"]]}
    assert {r for _, r in check(data=grown)} == {"over_ceiling"}


def test_a_held_case_under_its_held_count_must_have_its_line_lowered() -> None:
    stale = {**shipped(), "held": [{**h, "in_play": 10} for h in shipped()["held"]]}
    assert {r for _, r in check(data=stale)} == {"held_count_stale"}


def test_a_held_case_at_or_under_the_ceiling_must_have_its_line_removed() -> None:
    roomy = {**shipped(), "ceilings": {**shipped()["ceilings"], "unthreading": 9}}
    assert {r for _, r in check(data=roomy)} == {"held_under_ceiling"}


def test_the_loader_refuses_an_over_ceiling_case(monkeypatch: pytest.MonkeyPatch) -> None:
    tight = {**shipped(), "ceilings": {**shipped()["ceilings"], "diagnosis": 2}}
    monkeypatch.setattr(checks, "shipped", lambda: tight)
    with pytest.raises(ContentCheckError) as e:
        load_content()
    assert any(p.reason == "over_ceiling" and p.where.startswith("cases.") for p in e.value.problems)
