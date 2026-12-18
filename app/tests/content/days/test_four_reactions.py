"""Four choices get their reaction during the year (#1211): Abner's light in the window after the sleep tea or the tonic
(day 40), the almswoman released (day 46), the miller's girl renewed (day 47) and the almswoman's ring lapsing by neglect
(day 54). Each comes on the day it is placed on and steps aside where its neighbour speaks, and Wat says at most one
thing a morning in every state of Mother Sedge's three rings."""
from dataclasses import replace
from itertools import product

import pytest

from gotobeds_app import engine
from gotobeds_app.content.when_checks import placed_days
from gotobeds_app.engine.passing.beat_state import holds
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
CONTENT = LIB.content
DAYS = placed_days(CONTENT)
RINGS = "wat_sedge_rings"
START = engine.new_game(1, WORLD)
LAST_DAY = {"sedge_ferry": 43, "sedge_alms": 47, "sedge_girl": 47}
"""The day each ring gives way on entering, unrenewed."""
REPLIES = {"ferry": "ferry_wrong", "alms": "alms_wrong", "girl": "girl_wrong"}


def came(scene: str, state: engine.State) -> bool:
    return holds(state, WORLD, CONTENT.scene_by_id[scene].when)


def hung(ring: str) -> engine.Hung:
    return engine.Hung(ring=ring, due=0)


def world_at(day: int, answer: str | None, done: bool, renewed: frozenset[str]) -> engine.State:
    """Mother Sedge's rings on morning `day` when the visit ended `answer` (None: opened, never served), its release, if
    the reply was one, `done` or not, and the rings in `renewed` tied again where the answer left them to hang."""
    wall: list[engine.Hung] = []
    released: list[tuple[str, str]] = []
    result, diagnosed = answer or "none", ()
    for who, condition in REPLIES.items():
        ring = f"sedge_{who}"
        if answer == f"{who}_lapse":
            end = "lapsed"
        elif answer == f"{who}_release":
            diagnosed = ((RINGS, condition, answer),)
            end = "released" if done else "lapsed"
            result = {"ferry": "ferryman_freed", "alms": "almswoman_freed", "girl": "girl_freed"}[who] if done else "none"
        else:
            end = "hung" if ring in renewed else "lapsed"
        if end == "released":
            released.append((ring, end))
        elif end == "hung" or day < LAST_DAY[ring]:
            wall.append(hung(ring))
        else:
            released.append((ring, end))
    return replace(START, day=day, wall=tuple(wall), released=tuple(released), results=((RINGS, result),), diagnosed=diagnosed)


ANSWERS = [None, "declined", "ferry_lapse", "ferry_release", "alms_lapse", "alms_release", "girl_lapse", "girl_release"]


def scenarios(day: int) -> list[engine.State]:
    out: list[engine.State] = []
    for answer, done, renewed in product(ANSWERS, (True, False), (frozenset(), frozenset({"sedge_ferry"}), frozenset({"sedge_alms"}),
                                                                     frozenset({"sedge_girl"}), frozenset({"sedge_ferry", "sedge_alms", "sedge_girl"}))):
        if not done and not (answer or "").endswith("release"):
            continue
        out.append(world_at(day, answer, done, renewed))
    return out


def wat_scenes(day: int) -> list[str]:
    placed = CONTENT.played_by_day[day].beats[engine.Slot.MORNING]
    return [b for b in placed if b in CONTENT.scene_by_id and "wat" in CONTENT.scene_by_id[b].cast]


def playing(day: int, state: engine.State) -> list[str]:
    out: list[str] = []
    for scene in wat_scenes(day):
        if came(scene, state):
            out.append(scene)
            state = replace(state, results=(*state.results, (scene, "seen")))
    return out


@pytest.mark.parametrize(("scene", "day"), [("echo_abner_maud_sleep_light", 40), ("echo_alms_released", 46),
                                            ("echo_sedge_girl_renewed", 47), ("echo_sedge_alms_gone", 54)])
def test_each_comes_on_its_day(scene: str, day: int) -> None:
    assert DAYS[scene] == day


def test_the_miller_s_girl_line_that_names_monday_declares_it_and_plays_on_no_monday() -> None:
    line = CONTENT.line_by_id["echo_sedge_girl_renewed_said"]
    assert line.names_weekday == ("monday",)
    weekday = WORLD.calendar.facts(DAYS["echo_sedge_girl_renewed"]).weekday
    assert weekday != "monday"


@pytest.mark.parametrize("day", [44, 46, 47, 51, 54])
def test_wat_says_at_most_one_thing_a_morning_in_every_state_of_the_rings(day: int) -> None:
    found = [playing(day, s) for s in scenarios(day)]
    assert len(found) > 30 and any(found), "the check would pass on nothing"
    assert [f for f in found if len(f) > 1] == []


def test_the_new_wat_scenes_each_come_in_some_state() -> None:
    for scene, day in (("echo_alms_released", 46), ("echo_sedge_girl_renewed", 47), ("echo_sedge_alms_gone", 54)):
        assert any(scene in playing(day, s) for s in scenarios(day)), scene


def test_the_almswoman_released_comes_only_once_her_release_is_done() -> None:
    day = DAYS["echo_alms_released"]
    for answer, done, renewed in product(ANSWERS, (True, False), (frozenset(), frozenset({"sedge_ferry", "sedge_girl"}))):
        if not done and not (answer or "").endswith("release"):
            continue
        state = world_at(day, answer, done, renewed)
        assert came("echo_alms_released", state) == (answer == "alms_release" and done), (answer, done)


def test_the_girl_renewed_comes_only_where_her_ring_hangs_after_it_fell_due() -> None:
    day = DAYS["echo_sedge_girl_renewed"]
    for state in scenarios(day):
        ring = engine.ring_state(state, "sedge_girl")
        assert came("echo_sedge_girl_renewed", state) == (ring == "hung"), ring
    assert not came("echo_sedge_girl_renewed", replace(START, day=day)), "unhung"


def test_the_almswoman_gone_comes_for_every_lapse_by_neglect_and_beside_neither_sibling() -> None:
    day = DAYS["echo_sedge_alms_gone"]
    kinds = set[tuple[str, ...]]()
    for state in scenarios(day):
        lapsed = engine.ring_state(state, "sedge_alms") == "lapsed"
        playing_now = playing(day, state)
        siblings = {"echo_alms_ring_down", "echo_alms_promise_lapsed"} & set(playing_now)
        assert ("echo_sedge_alms_gone" in playing_now) == (lapsed and not siblings), playing_now
        assert len(siblings) <= 1 and (not siblings or "echo_sedge_alms_gone" not in playing_now)
        assert lapsed == bool(playing_now), playing_now
        kinds.add(tuple(playing_now))
    assert kinds == {(), ("echo_alms_ring_down",), ("echo_alms_promise_lapsed",), ("echo_sedge_alms_gone",)}


@pytest.mark.parametrize(("result", "comes"), [("abner_sleep_tea", True), ("abner_tonic", True), ("abner_release", False),
                                                ("maud_sleeps", False), ("declined", False), ("none", False)])
def test_abner_s_apology_comes_after_the_sleep_tea_or_the_tonic_only(result: str, comes: bool) -> None:
    state = replace(START, day=40, results=(("abner_maud_sleep", result),))
    assert came("echo_abner_maud_sleep_light", state) == comes
    assert not came("echo_abner_maud_sleep_light", replace(START, day=40)), "unmet"


def test_abner_s_apology_never_comes_beside_his_lapsed_release() -> None:
    both = ("echo_abner_maud_sleep_lapsed", "echo_abner_maud_sleep_light")
    for result in ("abner_sleep_tea", "abner_tonic", "abner_release", "maud_sleeps", "declined", "none"):
        state = replace(START, day=40, results=(("abner_maud_sleep", result),))
        assert sum(came(s, state) for s in both) <= 1, result


def test_abner_s_four_days_in_coldhythe_are_over_before_the_apology() -> None:
    visit = CONTENT.visit_by_id["abner_maud_sleep"]
    assert DAYS["abner_maud_sleep"] + (visit.due_in_days or 0) < DAYS["echo_abner_maud_sleep_light"]
    assert CONTENT.line_by_id["abner_asks_sleep"].spans[0].text.count("four days' work") == 1


def test_a_save_past_those_days_has_nothing_come_late() -> None:
    """A scene is placed on one day; a save already past it never has it offered, because a day's scenes come only on that day."""
    for scene in ("echo_abner_maud_sleep_light", "echo_alms_released", "echo_sedge_girl_renewed", "echo_sedge_alms_gone"):
        assert [d.day for d in CONTENT.days.played if scene in sum(d.beats.values(), ())] == [DAYS[scene]]
