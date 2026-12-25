"""Sleep in green and ague in harvest (#737): each copy adds the features its season's size needs, keeps one table with its
family, and says its own news and return lines; Ivy's sleep visit stays out once her forgetting is done."""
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
ENTRIES = POOL.pool
BY_ID = LIB.world().content.visit_by_id
LINES = {line.id: line for line in LIB.content.lines}

GREEN = {"hob_sleep_wrong_hours": ("sleep_wrong_hours", ["lost"]), "ivy_sleep_grief": ("sleep_grief", ["lost"])}
HARVEST = {"hob_ague_relapse": ["sick", "yellow"], "ivy_ague_relapse": ["sick", "yellow"]}
GATED = "ivy_sleep_grief_green"


def _points(line: str) -> set[tuple[str, str]]:
    return {(p.kind, p.id) for span in LINES[line].spans for p in span.points_at}


@pytest.mark.parametrize("base", [*GREEN, *HARVEST])
def test_each_copy_is_drawn_in_its_season_only_and_its_thaw_original_is_left_alone(base: str) -> None:
    season, suffix = ("green", "_green") if base in GREEN else ("harvest", "_harvest")
    [copy] = [c for c in ENTRIES if c.visit == base + suffix]
    [thaw] = [c for c in ENTRIES if c.visit == base]
    assert copy.seasons == (season,) and thaw.seasons in (("thaw",), ("winter", "thaw"))
    assert copy.events == thaw.events


@pytest.mark.parametrize("base", [*GREEN, *HARVEST])
def test_each_copy_adds_its_features_and_a_line_per_feature_that_points_at_only_it_and_returns_on_one_line(base: str) -> None:
    suffix = "_green" if base in GREEN else "_harvest"
    visit, plain = BY_ID[base + suffix], BY_ID[base]
    case, plain_case = LIB.cases[visit.case or ""], LIB.cases[plain.case or ""]
    added = [f.id for f in case.features[len(plain_case.features):]]
    assert added == (GREEN[base][1] if base in GREEN else HARVEST[base])
    assert check_case(case).ok
    grown = [base + "_grown", base + "_grown_more"][:len(added)]
    assert visit.request[len(plain.request):] == tuple(grown)
    assert [_points(g) for g in grown] == [{("feature", f)} for f in added]
    assert visit.again[0] == plain.again[0] == base + "_again"
    assert _points(base + "_again") == _points(plain.request[0])


def test_grief_may_doze_by_day_in_all_three_green_sleep_tables_and_nowhere_else() -> None:
    for name in ("sleep_day_coming", "sleep_grief", "sleep_wrong_hours"):
        thaw = next(c for c in LIB.cases[name].conditions if c.id == "grief")
        green = next(c for c in LIB.cases[name + "_green"].conditions if c.id == "grief")
        assert thaw.has["day"] == "no" and green.has["day"] == "either"


def test_harvest_ague_has_a_fourth_condition_a_posset_treats_and_no_spring_in_what_the_table_says() -> None:
    case = LIB.cases["ague_relapse_harvest"]
    assert [c.id for c in case.conditions] == ["ague", "spring_fever", "chill", "bilious"]
    assert case.treats["bilious"] == case.treats["chill"] == ("posset",)
    assert case.conditions[1].name == "A passing fever"
    assert "spring" not in " ".join([c.name for c in case.conditions] + [r.did or "" for r in case.remedies])


def test_the_reused_lines_name_no_cold_and_no_water_in_the_harvest_and_the_green_copies() -> None:
    for vid in ("hob_ague_relapse_harvest", "ivy_ague_relapse_harvest", "ivy_sleep_grief_green", "hob_sleep_wrong_hours_green"):
        lines = [*BY_ID[vid].request, *(n.line for n in BY_ID[vid].news), *(r.line for r in BY_ID[vid].on_outcome.values())]
        said = " ".join(LINES[line].text for line in lines).lower()
        for word in ("cold", "damp", "water", "heifer", "calving"):
            assert word not in said, (vid, word)


def _comes(lib: Library, results: tuple[tuple[str, str], ...]) -> bool:
    world = lib.world()
    state = replace(new_game(1, world), day=140, results=results)
    return GATED not in off_on(world, 140, holding(state, world))


def test_ivys_sleep_visit_comes_until_her_forgetting_is_done_and_not_after() -> None:
    assert _comes(LIB, ())
    assert _comes(LIB, (("ivy_forget", "declined"),))
    assert _comes(LIB, (("ivy_forget", "none"),)), "promised and missed: it is still undone"
    assert not _comes(LIB, (("ivy_forget", "ivy_face_lost"),))
    assert not _comes(LIB, (("ivy_forget", "ivy_face_kept"),))


def test_the_gate_can_fail_a_copy_with_the_when_taken_off_comes_after_the_forgetting() -> None:
    assert POOL is not None
    planted = replace(LIB, content=replace(LIB.content, customers=replace(POOL, pool=tuple(
        replace(c, when=None) if c.visit == GATED else c for c in ENTRIES))))
    assert _comes(planted, (("ivy_forget", "ivy_face_lost"),)), "the control: without its `when` the visit comes after the forgetting"
