"""The Assessor (`engine/marsh/assessor.py`): his ladder read from the chalk, his visits, the book away, the sealed back
room and the scenes that ride along. The calendar is build.py's (chalk on Saturdays: days 6, 13, 20, 27, 34) with
Cobb on Thursdays (days 4, 11, 18, 25, 32, 39)."""
from dataclasses import fields, replace

import pytest

from gotobeds_app.engine import (NO_CONTENT, Assessor, Days, Make, PlayedDay, Recipe, Refused, Reply, Riding, Scene, Sign, Slot,
                                 Stage, State, Visit, World, by_heart, book_back, calendar_from_data, calls, counter,
                                 enter, is_shut, level_now, make, owe, sealed_until)
from gotobeds_app.content import check_content
from gotobeds_app.engine.content.assessor import TELLING, assessor_from_data
from gotobeds_app.engine.content.error import ContentFormatError
from tests.marsh_contract.build import calendar_data, on

LAW = Assessor("cobb", (Stage("weighs", "weighs", "weighs your stock", 2, "weighs", "draft"),
                        Stage("notice", "notice", "notice", 3, "notice", "draft", book_away_days=14),
                        Stage("seal", "seals", "back room sealed", 4, "seal", "draft", seal_nights=5)),
               (Sign("tea", "weighs", "no_tea", "No tea", "draft"),), "draft", warning="warn")
STUCK_FOUR = (2, 8, 15, 22)
"""A keeping in each of the first four weeks: the readings on days 6, 13, 20 and 27 stick."""


def world(**content: object) -> World:
    data = calendar_data()
    data["events"].append({"id": "cobb", "name": "Cobb", "hour": 10, "when": {"weekdays": ["thursday"]}})
    return World(calendar_from_data(data), replace(NO_CONTENT, **{"assessor": LAW, **content}))


def stages(state: State, w: World) -> dict[int, str | None]:
    return {c.day: None if c.stage is None else c.stage.id for c in calls(state, w)}


def test_each_stuck_reading_climbs_a_stage_and_each_moving_one_steps_back() -> None:
    w = world()
    assert [level_now(on(d, STUCK_FOUR), w) for d in (6, 13, 20, 27)] == [1, 2, 3, 4]
    assert level_now(on(34, STUCK_FOUR), w) == 3, "a week with nothing worked moves the mark, and he steps back one"
    assert level_now(on(34, (*STUCK_FOUR, 29), (30,)), w) == 3, "a releasing cancels a working: the week moves"
    assert level_now(on(41, (*STUCK_FOUR, 29, 36)), w) == 4, "the ladder stops at the top stage"
    assert level_now(on(48, (*STUCK_FOUR, 29, 36)), w) == 3, "so one moving week always takes him back a stage"


def test_a_visit_reads_the_readings_before_it_and_is_known_once_they_are_chalked() -> None:
    w = world()
    assert stages(on(27, STUCK_FOUR), w) == {4: None, 11: None, 18: "weighs", 25: "notice", 32: "seal"}
    assert 32 not in stages(on(26, STUCK_FOUR), w), "Saturday's reading is not chalked yet"


def test_the_book_is_away_a_fortnight_from_the_notice_and_a_second_notice_does_not_extend_it() -> None:
    w = world()
    state = on(27, STUCK_FOUR)
    assert [book_back(state, w, d) for d in (24, 25, 38, 39)] == [None, 39, 39, None]
    early = World(w.calendar, replace(w.content, assessor=replace(LAW, stages=(replace(LAW.stages[1], level=1),))))
    again = on(19, (2, 8))
    assert stages(again, early) == {4: None, 11: "notice", 18: "notice"} and book_back(again, early, 24) == 25


RECIPE = Recipe("tea", (), (3, 2, 1), "tea", None, 1, Slot.MORNING, "draft")


@pytest.mark.parametrize(("made", "refused"), [(0, True), (1, True), (2, False)])
def test_while_the_book_is_away_only_a_recipe_known_by_heart_is_made(made: int, refused: bool) -> None:
    w = world(recipes=(RECIPE,))
    state = replace(on(26, STUCK_FOUR[:3]), slot=Slot.MORNING, hours_left=6, made=(("tea", made),) if made else ())
    assert by_heart(state, RECIPE) is not refused
    if refused:
        with pytest.raises(Refused) as raised:
            make(state, w, Make("tea"))
        assert raised.value.reason == "book_away"
    else:
        assert make(state, w, Make("tea")).held("tea") == 1
    assert make(replace(state, day=39), w, Make("tea")).held("tea") == 1, "the book is back"


def test_the_seal_shuts_five_nights_from_the_visit_and_nothing_else() -> None:
    w = world()
    state = on(27, STUCK_FOUR)
    assert [is_shut(state, w, d, Slot.NIGHT) for d in range(31, 38)] == [False, True, True, True, True, True, False]
    assert not is_shut(state, w, 32, Slot.MORNING) and not is_shut(state, w, 32, Slot.AFTERNOON)
    assert enter(state, w, 33, Slot.NIGHT).hours_left == 0 and sealed_until(state, w, 33) == 37
    assert not is_shut(on(27, STUCK_FOUR[:3]), w, 32, Slot.NIGHT), "three weeks stuck seals nothing"


NIGHT_JOB = Visit("job", "pat", "diagnosis", (), "case", (), {"ring": Reply("real_problem", "l", works="r")}, False, 2,
                  (), (), "draft")


def test_work_owed_at_night_is_refused_while_the_seal_leaves_no_night_before_it_falls_due() -> None:
    w = world()
    sealed = replace(on(32, STUCK_FOUR), slot=Slot.MORNING)
    with pytest.raises(Refused) as raised:
        owe(sealed, w, NIGHT_JOB, NIGHT_JOB.on_outcome["ring"], "ring")
    assert raised.value.reason == "back_room_sealed"
    later = replace(sealed, day=35)
    assert owe(later, w, NIGHT_JOB, NIGHT_JOB.on_outcome["ring"], "ring").ledger[-1].due == 37, "Tuesday's night is open"
    counter_job = replace(NIGHT_JOB, on_outcome={"cured": Reply("real_problem", "l")})
    assert owe(sealed, w, counter_job, counter_job.on_outcome["cured"], "cured").ledger


def _played(*days: int) -> Days:
    empty = {s: () for s in Slot}
    return Days(tuple(PlayedDay(d, {**empty, Slot.MORNING: ("pat_visit",)}, False, "draft") for d in days), ())


SCENES = tuple(Scene(i, (), (), "draft") for i in ("pat_visit", "weighs", "notice", "seal", "warn"))


def _beats(w: World, state: State, day: int) -> list[str | None]:
    s, out = replace(state, day=day, slot=Slot.MORNING, beat=0), list[str | None]()
    while (at := counter(s, w)) is not None:
        out.append(at)
        s = replace(s, beat=s.beat + 1)
    return out


def test_on_a_played_day_his_scene_rides_along_and_wat_warns_the_day_before() -> None:
    w, state = world(scenes=SCENES, days=_played(17, 18, 25)), on(17, STUCK_FOUR[:2])
    assert _beats(w, state, 17) == ["pat_visit", "warn"] and _beats(w, state, 18) == ["pat_visit", "weighs"]
    assert _beats(w, state, 25) == ["pat_visit"], "two weeks stuck then a moving one: he stands below the first stage"


def test_a_visit_on_a_day_nobody_played_is_told_once_on_the_next_played_morning() -> None:
    state = on(17, STUCK_FOUR[:3])
    assert {d: s for d, s in stages(replace(state, day=27), world()).items() if s} == {18: "weighs", 25: "notice", 32: "weighs"}
    w = world(scenes=SCENES, days=_played(17, 24, 26))
    assert _beats(w, state, 24) == ["pat_visit", "weighs", "warn"], "the news first, then tomorrow's warning"
    assert _beats(w, state, 26) == ["pat_visit", "notice"], "Thursday 18's weighing is not told again"
    gap = world(scenes=SCENES, days=_played(17, 26))
    assert _beats(gap, state, 26) == ["pat_visit", "notice"], "two visits unplayed: the higher stage alone is told"
    again = on(27, (*STUCK_FOUR[:3], 22))
    assert {d: s for d, s in stages(again, world()).items() if s} == {18: "weighs", 25: "notice", 32: "seal"}
    late = world(scenes=SCENES, days=_played(17, 33))
    assert _beats(late, again, 33) == ["pat_visit", "notice", "seal"], "the weighing drops; the notice took the book"


def test_a_lower_stage_is_not_told_on_the_morning_a_higher_one_is() -> None:
    state = on(17, STUCK_FOUR[:3])
    gap = world(scenes=SCENES, days=_played(17, 26))
    assert _beats(gap, state, 26) == ["pat_visit", "notice"], "weighs (18) and notice (25) both unplayed: only notice"


def test_the_highest_stage_alone_is_told_whichever_order_the_visits_came_in() -> None:
    state = on(33, STUCK_FOUR[:3])
    w = world(scenes=SCENES, days=_played(17, 33))
    assert {d: s for d, s in stages(state, w).items() if s} == {18: "weighs", 25: "notice", 32: "weighs"}
    assert _beats(w, state, 33) == ["pat_visit", "notice"], "weighs, notice, then weighs again: only notice"


def test_a_quiet_day_carries_no_rider_and_his_news_waits_for_the_next_day_that_is_not_quiet() -> None:
    empty = {s: () for s in Slot}
    days = Days(tuple(PlayedDay(d, {**empty, Slot.MORNING: ("pat_visit",)}, False, "draft", quiet=d == 18) for d in (17, 18, 19)),
                (), (Riding("ride"),))
    w, state = world(scenes=(*SCENES, Scene("ride", (), (), "draft")), days=days), on(17, STUCK_FOUR[:2])
    assert _beats(w, state, 17) == ["pat_visit", "warn", "ride"]
    assert _beats(w, state, 18) == ["pat_visit"], "no news, no warning and no riding scene"
    assert _beats(w, state, 19) == ["pat_visit", "weighs", "ride"], "his visit on 18 is told on the next day that is not quiet"


def test_every_stage_field_but_the_telling_ones_counts_as_an_effect() -> None:
    plain = Stage("s", "n", "l", 1, "sc", "draft")
    assert not plain.has_effect
    for f in fields(Stage):
        if f.name not in TELLING:
            assert replace(plain, **{f.name: 1}).has_effect, f"{f.name} is not counted as an effect"
    assert TELLING <= {f.name for f in fields(Stage)}


def test_a_stage_that_takes_something_is_told_beside_a_higher_one() -> None:
    state = on(33, (*STUCK_FOUR[:3], 22))
    w = world(scenes=SCENES, days=_played(17, 19, 33))
    assert _beats(w, state, 19) == ["pat_visit", "weighs"]
    assert _beats(w, state, 33) == ["pat_visit", "notice", "seal"], "the book is taken (notice) and the room sealed"


def test_wat_warns_only_of_a_visit_at_his_stage_or_higher() -> None:
    state = on(17, STUCK_FOUR[:3])
    w = world(scenes=SCENES, days=_played(17, 24), assessor=replace(LAW, warning_from=3))
    assert _beats(w, state, 17) == ["pat_visit"], "Thursday 18 only weighs"
    assert _beats(w, state, 24) == ["pat_visit", "weighs", "warn"], "Thursday 25 serves the notice"


def test_the_content_checks_name_what_the_assessor_points_at_that_is_not_there() -> None:
    w = world()
    found = {(p.where, p.reason) for p in check_content(w.content, w.calendar, {}) if p.where.startswith("assessor")}
    assert found == {("assessor.stages[0].scene", "unknown_id"), ("assessor.stages[1].scene", "unknown_id"),
                     ("assessor.stages[2].scene", "unknown_id"), ("assessor.warning", "unknown_id"),
                     ("assessor.signs[0].line", "unknown_id")}
    lost = World(w.calendar, replace(w.content, assessor=replace(LAW, visits_on="nobody", signs=(replace(LAW.signs[0], start="x"),))))
    assert {"assessor.visits_on", "assessor.signs[0].from"} <= {p.where for p in check_content(lost.content, lost.calendar, {})}


def _law(**stage: object) -> dict[str, object]:
    base = {"id": "weighs", "name": "weighs", "level": 1, "scene": "weighs", "source": "draft"}
    return {"visits_on": "cobb", "stages": [{**base, **stage}], "signs": [], "source": "draft"}


def test_the_warning_is_from_the_named_stage_or_else_the_first() -> None:
    assert assessor_from_data(_law(label="weighs", level=2)).warning_from == 2
    assert assessor_from_data({**_law(label="weighs", level=2), "warning_from": "weighs"}).warning_from == 2
    with pytest.raises(ContentFormatError, match="warning_from: unknown_id"):
        assessor_from_data({**_law(label="weighs"), "warning_from": "notice"})


@pytest.mark.parametrize("label", [None, ""])
def test_a_stage_with_no_short_label_is_refused(label: str | None) -> None:
    data = _law() if label is None else _law(label=label)
    with pytest.raises(ContentFormatError):
        assessor_from_data(data)
    assert assessor_from_data(_law(label="weighs your stock")).stages[0].label == "weighs your stock"
