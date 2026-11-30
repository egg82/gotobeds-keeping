"""Check 5, placement: every visit and scene appears exactly once across the played days' slots and `unplaced`."""
from collections.abc import Callable

import pytest

from tests.content_contract.build import Data, data, listing


def day(number: int, morning: list[str] | None = None, afternoon: list[str] | None = None,
        night: list[str] | None = None) -> Data:
    return {"day": number, "morning": morning or [], "afternoon": afternoon or [], "night": night or [],
            "source": "draft"}


def unplaced(beat: str, week: int = 1) -> Data:
    return {"beat": beat, "week": week, "source": "draft"}


def test_each_beat_placed_once_is_sound_wherever_it_is_placed() -> None:
    d = data()
    d["days"] = {"played": [day(2, ["dusk"]), day(5, [], ["ann_visit"], ["bo_visit"])], "unplaced": []}
    assert listing(d) == []
    d["days"] = {"played": [], "unplaced": [unplaced("dusk"), unplaced("ann_visit", 2), unplaced("bo_visit", 3)]}
    assert listing(d) == []


@pytest.mark.parametrize("slot", ["morning", "afternoon", "night"])
def test_a_beat_in_any_played_slot_counts_as_placed(slot: str) -> None:
    d = data()
    d["days"] = {"played": [day(1, ["ann_visit"], ["bo_visit"]), {**day(2), slot: ["dusk"]}], "unplaced": []}
    assert listing(d) == []


def test_a_visit_placed_nowhere_is_unplaced_at_the_visit() -> None:
    d = data()
    d["days"]["played"][0]["afternoon"] = []
    assert listing(d) == [("visits[1]", "unplaced", ())]


def test_a_scene_placed_nowhere_is_unplaced_at_the_scene() -> None:
    d = data()
    d["days"]["unplaced"] = []
    assert listing(d) == [("scenes[0]", "unplaced", ())]


def test_a_beat_in_a_slot_twice_is_placed_twice_at_the_beat() -> None:
    d = data()
    d["days"]["played"][0]["morning"] = ["ann_visit", "ann_visit"]
    assert listing(d) == [("visits[0]", "placed_twice", ())]


def _second_slot(d: Data) -> None:
    d["days"]["played"][0]["night"].append("ann_visit")


def _second_day(d: Data) -> None:
    d["days"]["played"].append(day(2, ["bo_visit"]))


def _also_unplaced(d: Data) -> None:
    d["days"]["unplaced"].append(unplaced("bo_visit"))


def _scene_twice_unplaced(d: Data) -> None:
    d["days"]["unplaced"].append(unplaced("dusk", 2))


REPEATS: list[Callable[[Data], None]] = [_second_slot, _second_day, _also_unplaced, _scene_twice_unplaced]


def test_a_beat_in_two_slots_two_days_or_played_and_unplaced_is_placed_twice() -> None:
    for edit in REPEATS:
        d = data()
        edit(d)
        problems = listing(d)
        assert len(problems) == 1 and problems[0][1] == "placed_twice", problems


def test_placed_twice_is_reported_once_however_many_times_the_beat_repeats() -> None:
    d = data()
    d["days"]["played"][0]["morning"] = ["ann_visit"] * 4
    assert listing(d) == [("visits[0]", "placed_twice", ())]


def test_a_scenes_repeat_is_reported_at_the_scene_not_a_visit() -> None:
    d = data()
    d["days"]["played"][0]["night"] = ["dusk"]
    assert listing(d) == [("scenes[0]", "placed_twice", ())]


def test_a_placement_of_an_unknown_beat_is_unknown_id_at_its_slot_and_index() -> None:
    d = data()
    d["days"]["played"][0]["night"] = ["ghost"]
    d["days"]["played"][0]["morning"] = ["ann_visit", "ghost2"]
    assert listing(d) == [("days.played[0].morning[1]", "unknown_id", ()),
                          ("days.played[0].night[0]", "unknown_id", ())]


def test_an_unplaced_entry_naming_an_unknown_beat_is_unknown_id_at_its_beat() -> None:
    d = data()
    d["days"]["unplaced"].append(unplaced("ghost", 2))
    assert listing(d) == [("days.unplaced[1].beat", "unknown_id", ())]


def test_a_line_id_is_not_a_beat() -> None:
    d = data()
    d["days"]["unplaced"].append(unplaced("ann_ask"))
    assert listing(d) == [("days.unplaced[1].beat", "unknown_id", ())]


def test_unknown_ids_are_reported_in_played_then_unplaced_order_by_day_slot_and_index() -> None:
    d = data()
    d["days"]["played"] = [day(1, ["ann_visit"], ["bo_visit", "g1"], ["g2"]), day(3, ["g3"])]
    d["days"]["unplaced"] = [unplaced("dusk"), unplaced("g4")]
    assert [w for w, _, _ in listing(d)] == ["days.played[0].afternoon[1]", "days.played[0].night[0]",
                                            "days.played[1].morning[0]", "days.unplaced[1].beat"]


def test_unplaced_and_placed_twice_problems_follow_the_visits_then_the_scenes() -> None:
    d = data()
    d["visits"].append({**d["visits"][1], "id": "bo_again"})
    d["scenes"].append({**d["scenes"][0], "id": "dusk2"})
    d["days"]["unplaced"] = []
    d["days"]["played"][0]["night"] = ["bo_visit"]
    assert listing(d) == [("visits[1]", "placed_twice", ()), ("visits[2]", "unplaced", ()),
                          ("scenes[0]", "unplaced", ()), ("scenes[1]", "unplaced", ())]


def test_a_beat_listed_by_an_unplaced_entry_and_a_played_day_is_not_unplaced() -> None:
    d = data()
    d["days"]["played"][0]["afternoon"] = []
    d["days"]["unplaced"].append(unplaced("bo_visit", 2))
    assert listing(d) == []
