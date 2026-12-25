"""Sleep and tooth in winter and harvest (#806): four thaw visits are drawn in winter too, Hob's sleep has a winter visit
of its own, and four families have a harvest copy whose fourth feature alone splits a fourth condition from the rest."""
from dataclasses import replace

import pytest

from gotobeds_app.content import Library
from gotobeds_app.engine import new_game
from gotobeds_app.engine.counter.customers import holding, off_on
from gotobeds_app.minigames.diagnosis import check_case
from gotobeds_app.services import shipped

LIB = shipped()
POOL = LIB.content.customers
assert POOL is not None
ENTRIES = {c.visit: c for c in POOL.pool}
BY_ID = LIB.world().content.visit_by_id
LINES = {line.id: line for line in LIB.content.lines}

WIDENED = ("amos_sleep_day_coming", "ivy_sleep_grief", "hob_tooth_hollow", "amos_tooth_abscess")
HARVEST = {
    "amos_sleep_day_coming": ("harder", "worn_out", "rest"),
    "ivy_sleep_grief": ("harder", "worn_out", "rest"),
    "hob_tooth_hollow": ("ear", "earache", "salt_bag"),
    "amos_tooth_abscess": ("ear", "earache", "salt_bag"),
}


def _points(line: str) -> set[tuple[str, str]]:
    return {(p.kind, p.id) for span in LINES[line].spans for p in span.points_at}


def _said(vid: str) -> str:
    visit = BY_ID[vid]
    lines = [*visit.request, *(n.line for n in visit.news), *(r.line for r in visit.on_outcome.values())]
    return " ".join(LINES[line].text for line in lines).lower()


def test_four_thaw_visits_come_in_winter_too_and_the_calving_and_carter_ones_stay_in_thaw() -> None:
    assert all(ENTRIES[v].seasons == ("winter", "thaw") for v in WIDENED)
    assert ENTRIES["hob_sleep_wrong_hours"].seasons == ("thaw",)
    assert ENTRIES["josiah_tooth_wind"].seasons == ("thaw",)
    assert not any(v.startswith("josiah_tooth_wind") and v.endswith(("_winter", "_harvest")) for v in ENTRIES)
    assert "hob_sleep_wrong_hours_harvest" not in ENTRIES


def test_hobs_winter_sleep_visit_reads_the_thaw_table_and_says_nothing_of_heifers() -> None:
    winter, thaw = BY_ID["hob_sleep_wrong_hours_winter"], BY_ID["hob_sleep_wrong_hours"]
    assert ENTRIES[winter.id].seasons == ("winter",)
    assert winter.case == thaw.case and winter.request[0] == thaw.request[0]
    assert _points(winter.request[1]) == _points(thaw.request[1]) == {("feature", "off"), ("feature", "day")}
    assert (winter.again, winter.again_signs) == (thaw.again, thaw.again_signs)
    assert "heifer" not in _said(winter.id) and "heifer" in _said(thaw.id)


@pytest.mark.parametrize("base", HARVEST)
def test_each_harvest_copy_adds_one_feature_to_its_green_table_and_one_line_pointing_at_only_it(base: str) -> None:
    feature = HARVEST[base][0]
    visit, green = BY_ID[base + "_harvest"], BY_ID[base + "_green"]
    case, green_case = LIB.cases[visit.case or ""], LIB.cases[green.case or ""]
    assert ENTRIES[visit.id].seasons == ("harvest",) and ENTRIES[visit.id].when == ENTRIES[green.id].when
    assert [f.id for f in case.features] == [f.id for f in green_case.features] + [feature]
    verdict = check_case(case)
    assert verdict.ok and verdict.min_reading == 3
    assert len(visit.request) == len(green.request) + 1
    assert _points(visit.request[-1]) == {("feature", feature)}
    assert [_points(r) for r in visit.request[:-1]] == [_points(r) for r in green.request]
    assert (visit.again, visit.again_signs) == (green.again, green.again_signs)


@pytest.mark.parametrize("base", HARVEST)
def test_the_fourth_condition_turns_on_the_new_feature_alone_and_shares_a_remedy_the_table_has(base: str) -> None:
    feature, condition, remedy = HARVEST[base]
    case = LIB.cases[BY_ID[base + "_harvest"].case or ""]
    *older, fourth = case.conditions
    assert fourth.id == condition and fourth.has == {f.id: ("yes" if f.id == feature else "either") for f in case.features}
    assert all(c.has[feature] == "either" for c in older)
    assert case.treats[condition] == (remedy,) and any(remedy in case.treats[c.id] for c in older)
    assert case.truth[feature] == "no"


def test_ivys_harvest_line_says_when_she_lost_him_in_words_true_on_every_harvest_day() -> None:
    assert "less than a year" in _said("ivy_sleep_grief_green")
    assert "less than a year" not in _said("ivy_sleep_grief_harvest")
    assert "last year, at martinmas" in _said("ivy_sleep_grief_harvest")


def _comes(lib: Library, results: tuple[tuple[str, str], ...]) -> bool:
    world = lib.world()
    state = replace(new_game(1, world), day=200, results=results)
    return "ivy_sleep_grief_harvest" not in off_on(world, 200, holding(state, world))


def test_ivys_harvest_sleep_visit_stops_once_her_forgetting_is_done() -> None:
    assert _comes(LIB, ())
    assert _comes(LIB, (("ivy_forget", "none"),)), "promised and missed: it is still undone"
    assert not _comes(LIB, (("ivy_forget", "ivy_face_lost"),))
