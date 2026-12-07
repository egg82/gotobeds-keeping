"""`workings/ceilings.json`: each working's case sizes follow its size plan, checked at load (#317). A built case off its row or
with no row is refused at its path; a row over the ceiling needs a reason; a releasing's start over the ceiling needs
a row; a row whose case is not built yet is only read out."""
import json
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from gotobeds_app.content import ContentCheckError, load_content
from gotobeds_app.content.ceilings import built, check_ceilings, checks, shipped, spread
from gotobeds_app.content.load import DATA, Library
from tests.content_contract.build import calendar, data, write

LIB = load_content()
CEILINGS_FILE_EXISTS = checks.CEILINGS_FILE.is_file()


def check(lib: Library = LIB, data: dict[str, Any] | None = None) -> list[tuple[str, str, tuple[str, ...]]]:
    law = shipped() if data is None else data
    found = check_ceilings(lib.content, lib.cases, lib.callings, lib.threadings, lib.unthreadings, lib.forgettings, law)
    return [(p.where, p.reason, p.detail) for p in found]


def plan(**edit: list[dict[str, Any]]) -> dict[str, Any]:
    law = deepcopy(shipped())
    law["plan"].update(edit)
    return law


def rows(working: str) -> list[dict[str, Any]]:
    return deepcopy(shipped()["plan"][working])


def sizes() -> dict[checks.Key, int]:
    return built(LIB.content, LIB.cases, LIB.callings, LIB.threadings, LIB.unthreadings, LIB.forgettings)


def padded[T](items: tuple[T, ...]) -> tuple[T, ...]:
    return items + items[-1:]


def test_the_shipped_content_follows_its_plan_which_the_loader_reads() -> None:
    assert checks.CEILINGS_FILE == DATA / "workings" / "ceilings.json" and CEILINGS_FILE_EXISTS
    assert check() == []


def test_a_diagnosis_case_grown_past_its_row_is_refused_at_its_path() -> None:
    key, case = next(iter(LIB.cases.items()))
    n = len(case.features)
    grown = replace(LIB, cases={**LIB.cases, key: replace(case, features=padded(case.features))})
    assert check(grown) == [(f"cases.{key}", "off_plan", (f"{n + 1}!={n}",))]


def test_a_diagnosis_case_with_more_conditions_than_the_ceiling_is_refused() -> None:
    most = shipped()["diagnosis_conditions"]
    key, case = max(LIB.cases.items(), key=lambda kc: len(kc[1].conditions))
    assert len(case.conditions) == most, "the shipped ramp reaches the ceiling"
    grown = replace(LIB, cases={**LIB.cases, key: replace(case, conditions=padded(case.conditions))})
    assert check(grown) == [(f"cases.{key}", "too_many_conditions", (f"{most + 1}>{most}",))]


def test_the_other_workings_are_held_to_their_rows_too() -> None:
    key, calling = next(iter(LIB.callings.items()))
    tkey, thread = next(iter(LIB.threadings.items()))
    fkey, forgetting = next(iter(LIB.forgettings.items()))
    grown = replace(LIB, callings={**LIB.callings, key: replace(calling, case=replace(calling.case, items=padded(calling.case.items)))},
                    threadings={**LIB.threadings, tkey: replace(thread, charms=padded(thread.charms))},
                    forgettings={**LIB.forgettings, fkey: replace(forgetting, herbs=padded(forgetting.herbs))})
    assert {(w, r) for w, r, _ in check(grown)} == {
        (f"callings.{key}", "off_plan"), (f"threadings.{tkey}", "off_plan"), (f"forgettings.{fkey}", "off_plan")}


def test_a_built_case_with_no_row_is_refused() -> None:
    first, *rest = rows("diagnosis")
    assert check(data=plan(diagnosis=rest)) == [(f"cases.{first['case']}", "unplanned", ())]


def test_a_row_whose_case_is_not_built_yet_is_not_checked_but_read_out() -> None:
    future = plan(bottle=rows("bottle") + [{"case": "not_built_yet", "pieces": 6}])
    assert check(data=future) == []
    [bottle] = [s for s in spread(future, sizes()) if s.working == "bottle"]
    assert ("not_built_yet", None, 6, None) in bottle.rows and bottle.unbuilt >= 1


def test_a_row_over_the_ceiling_needs_a_reason() -> None:
    ceiling = shipped()["ceilings"]["bottle"]
    over = rows("bottle") + [{"case": "not_built_yet", "pieces": ceiling + 1}]
    assert check(data=plan(bottle=over)) == [("callings.not_built_yet", "over_ceiling", (f"{ceiling + 1}>{ceiling}",))]
    over[-1]["reason"] = "planted"
    assert check(data=plan(bottle=over)) == []


def test_the_two_miss_start_is_a_planned_row_with_its_reason() -> None:
    found = [r for r in rows("unthreading") if "settled" in r]
    assert [(r["case"], r["settled"], r["pieces"]) for r in found] == [("maud_years", [], 7), ("maud_years_warned", [], 7)]
    assert all(r["reason"] for r in found)
    unreasoned = [{k: v for k, v in r.items() if k != "reason"} for r in rows("unthreading")]
    assert check(data=plan(unthreading=unreasoned)) == [(f"unthreadings.{c}", "over_ceiling", ("7>5", "settled="))
                                                         for c in ("maud_years", "maud_years_warned")]


def test_a_releasing_start_over_the_ceiling_that_no_row_names_is_refused() -> None:
    unnamed = [r for r in rows("unthreading") if "settled" not in r]
    assert check(data=plan(unthreading=unnamed)) == [(f"unthreadings.{c}", "over_ceiling", ("7>5", "settled="))
                                                     for c in ("maud_years", "maud_years_warned")]


def test_a_named_start_the_case_cannot_meet_is_off_plan() -> None:
    stale = [{**r, "settled": ["twelfth"]} if "settled" in r else r for r in rows("unthreading")]
    found = check(data=plan(unthreading=stale))
    assert ("unthreadings.maud_years", "off_plan", ("-!=7", "settled=twelfth")) in found


def test_a_case_planned_twice_is_refused() -> None:
    twice = rows("threading") + rows("threading")[:1]
    assert check(data=plan(threading=twice)) == [(f"threadings.{twice[0]['case']}", "duplicate_id", ())]


def test_a_releasing_whose_visits_wait_on_an_earlier_one_counts_only_starts_after_it() -> None:
    whole = {k[2] for k in sizes() if k[:2] == ("unthreading", "maud_whole")}
    assert whole == {None}, "her last visit comes only once her years are released"
    years = {k[2]: n for k, n in sizes().items() if k[:2] == ("unthreading", "maud_years")}
    assert years == {None: 3, ("nights",): 5, (): 7}, "the make-up meets the same starts as Abner 3"
    warned = {k[2]: n for k, n in sizes().items() if k[:2] == ("unthreading", "maud_years_warned")}
    assert warned == years, "the warned twin meets the same starts as the releasing it stands beside"


def test_the_guided_first_keeps_three_live_charms() -> None:
    assert sizes()[("unthreading", "maud_nights", None)] == 3


def test_the_readout_counts_each_workings_spread_against_its_ceiling() -> None:
    [unthreading] = [s for s in spread(shipped(), sizes()) if s.working == "unthreading"]
    assert unthreading.over == 2 and unthreading.unbuilt == 0
    assert sum(k for _, k in unthreading.sizes) == len(unthreading.rows)


def test_the_loader_checks_a_plan_in_the_data_and_none_without_one(tmp_path: Path) -> None:
    d = write(data(), tmp_path)
    loaded = load_content(d, calendar())
    (d / "workings").mkdir()
    law = {"ceilings": shipped()["ceilings"], "diagnosis_conditions": shipped()["diagnosis_conditions"], "plan": {
        "diagnosis": [{"case": k, "pieces": len(c.features) + 1} for k, c in loaded.cases.items()],
        "threading": [{"case": k, "pieces": len(c.charms)} for k, c in loaded.threadings.items()]}}
    (d / "workings" / "ceilings.json").write_text(json.dumps(law))
    with pytest.raises(ContentCheckError) as e:
        load_content(d, calendar())
    assert {p.reason for p in e.value.problems} == {"off_plan"} and loaded.cases
