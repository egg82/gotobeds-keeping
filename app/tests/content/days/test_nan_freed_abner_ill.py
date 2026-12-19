"""Two reactions that were missing (#1217). Nan, once her keeping is undone, is seen on a stick near day 124 and on the
church wall near day 200, and not when the ask went another way; and Abner's grinning week-end
echo on day 201 steps aside for a line that says Maud's ankles are swollen when her dropsy visit ended without her
being helped; and a shopkeeper who let out her years without a warning hears of it at that visit. Each test starts from a state on the day holding the results the run would have reached."""
import pytest

from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.engine import EndSlot, Next, Slot, State, apply, counter
from gotobeds_app.services import shipped
from tests.content.customers.story_world import story_world
from tests.content.test_wat_later_visits import morning

LIB = shipped()
WORLD = story_world(LIB)
YEARS, DROPSY = "abner_maud_years", "abner_maud_dropsy"
RELEASED = ("maud_grey_hair", "maud_grey_warned")
NOT_HELPED = ("declined", "none", "abner_comfrey", "abner_rub", "unmet")


def shown(state: State) -> list[str]:
    """The beats that come to the counter on `state`'s day, played in order."""
    day, out = state.day, list[str]()
    while state.day == day and state.slot is not Slot.NIGHT:
        beat = counter(state, WORLD)
        out += [beat] if beat else []
        state = apply(state, Next() if beat else EndSlot(), WORLD)
    return out


FREED = (("nan_undo_gran", "gran_freed"),)


@pytest.mark.parametrize(("day", "scene"), [(131, "echo_nan_freed_stick"), (205, "echo_nan_freed_wall")])
def test_nan_is_seen_after_her_keeping_is_undone(day: int, scene: str) -> None:
    assert scene in shown(morning(day, results=FREED))


@pytest.mark.parametrize(("day", "scene"), [(131, "echo_nan_freed_stick"), (205, "echo_nan_freed_wall")])
@pytest.mark.parametrize("result", ["declined", "left", "none"])
def test_she_is_not_seen_there_when_the_undoing_went_another_way(day: int, scene: str, result: str) -> None:
    assert scene not in shown(morning(day, results=(("nan_undo_gran", result),)))
    assert scene not in shown(morning(day))


def test_no_ending_is_fixed_by_the_days_she_is_seen_on() -> None:
    ending = LIB.content.endings
    assert ending is not None and 205 < ending.day
    for scene in ("echo_nan_freed_stick", "echo_nan_freed_wall"):
        when = LIB.content.scene_by_id[scene].when
        assert when is not None and not any(c.ending for c in when.conditions)


def test_nans_scenes_stand_on_free_days_and_name_a_person_who_is_there() -> None:
    days = {d.day: d for d in LIB.content.days.played}
    for day, scene in ((131, "echo_nan_freed_stick"), (205, "echo_nan_freed_wall")):
        assert days[day].beats[Slot.MORNING] == (scene,)
        assert LIB.content.scene_by_id[scene].cast == ()


@pytest.mark.parametrize("years", RELEASED)
@pytest.mark.parametrize("dropsy", NOT_HELPED)
def test_abners_grin_gives_way_to_maud_unwell_when_the_dropsy_visit_ended_unhelped(years: str, dropsy: str) -> None:
    beats = shown(morning(201, results=((YEARS, years), (DROPSY, dropsy))))
    assert "echo_break_201a_ill" in beats and "echo_break_201a" not in beats


@pytest.mark.parametrize("years", RELEASED)
def test_abners_grin_stands_where_maud_was_helped(years: str) -> None:
    beats = shown(morning(201, results=((YEARS, years), (DROPSY, "abner_angelica"))))
    assert "echo_break_201a" in beats and "echo_break_201a_ill" not in beats


@pytest.mark.parametrize("years", ["none", "declined", "abner_maud_tonic", "abner_chamomile"])
def test_neither_abner_line_comes_where_her_years_were_not_let_out(years: str) -> None:
    beats = shown(morning(201, results=((YEARS, years), (DROPSY, "unmet"))))
    assert "echo_break_201b" in beats and not {"echo_break_201a", "echo_break_201a_ill"} & set(beats)


ASKS = ["abner_no_words", "abner_gate_cross", "abner_asks_ankles", "abner_no_fever_pillows"]


@pytest.mark.parametrize(("years", "last"), [("maud_grey_hair", ["abner_never_warned"]), ("maud_grey_warned", [])])
def test_abner_says_last_that_you_never_warned_him_and_only_where_you_did_not(years: str, last: list[str]) -> None:
    state = morning(184, results=((YEARS, years),))
    while counter(state, WORLD) not in (DROPSY, None):
        state = apply(state, Next(), WORLD)
    view = counter_view(state, WORLD)
    assert view is not None and view.beat == DROPSY
    ids = [x.id for x in view.lines]  # a save that never met Abner has his arrival first
    assert ids[ids.index(ASKS[0]):] == ASKS + last
    assert not any(s.points_at for x in view.lines if x.id in last for s in x.spans)
