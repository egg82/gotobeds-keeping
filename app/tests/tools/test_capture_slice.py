"""A pull request's capture slice (tools/capture_sets.py `slice_sets`): the cheapest set of each kind always, a set whose
capture folder the change touched while the budget allows, and the touched sets past it named for the nightly; and the
nightly's check for committed fixtures no set writes can fire."""
import dataclasses

from capture_sets import BY_HAND, SETS, SLICE_SECONDS, TEST, CaptureSet, folder, slice_sets, uncaptured

COUNTER = "app/client/test/counter/fixtures/day1.json"


def names(sets: tuple[CaptureSet, ...]) -> set[str]:
    return {c.name for c in sets}


def test_an_untouched_change_plays_the_cheapest_set_of_each_kind():
    played, left = slice_sets(SETS, [])
    assert names(played) == {"terms", "forgetting", "assessor"} and left == ()
    assert {c.kind for c in played} == {c.kind for c in SETS}
    assert sum(c.seconds for c in played) <= SLICE_SECONDS


def test_a_touched_folder_adds_its_sets_cheapest_first_and_names_those_past_the_budget():
    played, left = slice_sets(SETS, [COUNTER, "app/gotobeds_app/engine/day.py"])
    counter = {c.name for c in SETS if c.folder == "counter/fixtures"}
    assert names(played) - {"terms", "forgetting", "assessor"} == {"counter_ways"}
    assert names(left) == counter - {"counter_ways"}
    assert sum(c.seconds for c in played) <= SLICE_SECONDS < sum(c.seconds for c in played) + min(c.seconds for c in left)


def test_a_touched_set_within_the_budget_is_played_and_the_folders_resolve():
    played, left = slice_sets(SETS, ["app/client/test/bottle/fixtures/capture.py"])
    assert "bottle" in names(played) and left == ()
    assert all((TEST.parents[2] / folder(c) / "capture.py").is_file() for c in SETS)


def test_a_new_kind_gets_its_own_representative():
    planted = dataclasses.replace(SETS[0], name="planted", kind="planted-kind", seconds=1)
    assert "planted" in names(slice_sets((*SETS, planted), [])[0])


def test_the_orphan_check_can_fire():
    committed = {str(p.relative_to(TEST)) for p in TEST.rglob("*.json")}
    assert committed - BY_HAND.keys()
    assert uncaptured(committed - BY_HAND.keys()) == []
    assert uncaptured(set()) == sorted(committed - BY_HAND.keys())
