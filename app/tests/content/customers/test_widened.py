"""The widened pool (#633): nine thaw-only readings, Tom after Lady Day, Josiah on carter days, Agnes once she has walked
home, and foxglove an ankles remedy in harvest, never for Maud's dropsy."""
from gotobeds_app.engine import after_day
from gotobeds_app.minigames.diagnosis import winners
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
POOL = LIB.content.customers
assert POOL is not None
ENTRIES = POOL.pool
BY_ID = WORLD.content.visit_by_id
THAW_ONLY = [c for c in ENTRIES if c.seasons == ("thaw",)]
REGULARS = ("hob", "ivy", "amos", "wilf")


def test_nine_readings_come_in_thaw_only_and_no_regular_has_more_than_three() -> None:
    who = [BY_ID[c.visit].villager for c in THAW_ONLY]
    assert len(who) == 9
    assert all(who.count(v) <= 3 for v in REGULARS)


def test_tom_waits_for_lady_day_josiah_for_the_carter_and_agnes_for_her_walk() -> None:
    by = {v: [c for c in ENTRIES if BY_ID[c.visit].villager == v] for v in ("tom", "josiah", "agnes")}
    assert all(c.when is not None and [k.beat for k in c.when.conditions] == ["tom_lady_day"] for c in by["tom"]) and by["tom"]
    assert all(after_day(LIB.content, c) == 54 for c in by["tom"])
    assert all(c.events == ("carter",) and c.when is None for c in by["josiah"]) and by["josiah"]
    assert all(c.when is not None and [k.beat for k in c.when.conditions] == ["agnes_walks_home"] for c in by["agnes"]) and by["agnes"]
    assert {c.seasons for c in by["agnes"]} == {("green",), ("harvest",)}


LADY_DAY = ("tom_lady_day", "tom_lady_day_cough", "tom_lady_day_cough_late")
"""Tom's Lady Day scene and its two coughing variants; exactly one shows on every route
(tests/content/regulars/test_stepping_aside.py)."""


def test_the_lady_day_scenes_are_toms_alone_and_share_their_slot_with_no_scene_of_bryonys() -> None:
    assert all(WORLD.content.scene_by_id[s].cast == ("tom",) for s in LADY_DAY)
    slots = WORLD.content.played_by_day[54].beats
    here = next(bs for bs in slots.values() if "tom_lady_day" in bs)
    assert [b for b in here if b not in LADY_DAY] == ["wilf_smoke"], "beside Wilf's smoke, never a scene about Tom and Bryony"
    assert set(LADY_DAY) <= set(here)


def test_foxglove_is_an_ankles_shelf_remedy_in_harvest_and_never_an_answer_for_maud() -> None:
    maud = LIB.cases["abner_maud_dropsy"]
    assert not any("foxglove" in r.id or "foxglove" in r.outcome for r in maud.remedies)
    assert [a.remedy for a in winners(maud)] == ["angelica_maud"]
    holders = {c.id for c in LIB.cases.values() if any(r.outcome == "gave_foxglove" for r in c.remedies)}
    assert holders == {"ankles_swollen_harvest", "ankles_standing_harvest"}
    assert all([f.id for f in LIB.cases[c].features[:2]] == ["ankles", "breath"] for c in holders), "the ankles family only"
    entries = [c for c in ENTRIES if BY_ID[c.visit].case in holders]
    assert len(entries) == len(holders) and all(c.seasons == ("harvest",) for c in entries)
    assert {BY_ID[c.visit].villager for c in entries} >= {"amos"}
    assert not any(r.id == "foxglove" for r in LIB.content.remedies), "no counter remedy: nothing to make"
