"""The kept and lapsed promises' echoes (#760): each comes on a played day after the visit it answers and before the
ending day, and the three whose lines lean on another beat come after it at the counter: Wilf's cut hands before he
asks for the step charm, Kit's cart ride after Josiah's shawl, and the boy's double knots after Lettice first says them."""
from dataclasses import replace

import pytest

from gotobeds_app import engine
from gotobeds_app.api.counter_views import counter_view
from gotobeds_app.content.when_checks import placed_days
from gotobeds_app.engine.passing.beat_state import comes
from gotobeds_app.services import shipped

ECHOES = ("echo_abner_dropsy_kept", "echo_abner_dropsy_lapsed", "echo_jory_kept", "echo_bryony_cottage_unkept",
          "echo_wat_browband_left", "echo_bryony_reeds_left", "echo_ivy_ring_kept", "echo_amos_bell_kept",
          "echo_bryony_fen_left", "echo_lettice_smoke_left", "echo_wilf_eels_left",
          "echo_abner_whole_promised", "echo_abner_let_go", "echo_kit_easy_end", "echo_kit_linctus", "echo_kit_saltcote",
          "echo_boy_tea", "echo_boy_myrtle", "echo_boy_awake", "echo_tom_cough", "echo_tom_cough_late",
          "echo_lettice_remembers", "echo_abner_changing_no_early", "echo_abner_water_no_early",
          "echo_abner_more_angelica", "echo_abner_leave_ring", "echo_abner_tonic_again", "echo_abner_tea_again",
          "echo_abner_dropsy_wrong", "echo_agnes_wart_tied", "echo_agnes_wart_left", "echo_amos_bell_lapsed",
          "echo_friend_again", "echo_friend_unslept", "echo_ivy_ring_lapsed", "echo_jory_drunk",
          "echo_josiah_shawl_lapsed", "echo_coat_on_rail", "echo_coat_on_rail_none", "echo_boy_still_walks",
          "echo_gran_fair_kept", "echo_tom_forget_lapsed", "echo_alms_still_waiting", "echo_kit_cough_undecided",
          "echo_kit_not_due", "echo_kit_plate", "echo_kit_asked_again", "echo_alms_ring_down", "echo_browband_lapsed",
          "echo_wilf_forget_lapsed")


def _slot(day: int, slot: str) -> tuple[str, ...]:
    played = shipped().content.played_by_day[day]
    return next(beats for s, beats in played.beats.items() if s.value == slot)


def test_each_echo_comes_after_its_visit_and_before_the_ending_day() -> None:
    content = shipped().content
    days, end = placed_days(content), content.endings.day if content.endings is not None else 0
    for echo in ECHOES:
        when = content.scene_by_id[echo].when
        assert when is not None and when.beat is not None
        assert days[when.beat] <= days[echo] < end, echo


def test_wilf_shows_his_hands_before_he_asks_for_the_charm() -> None:
    beats = _slot(9, "afternoon")
    assert beats.index("echo_wilf_eels_left") < beats.index("wilf_bottle")


def test_josiah_tells_of_the_cart_after_his_shawl() -> None:
    beats = _slot(261, "morning")
    assert beats.index("josiah_shawl") < beats.index("echo_kit_saltcote")


def test_the_double_knots_are_said_first_at_lettices_visit() -> None:
    content, days = shipped().content, placed_days(shipped().content)
    assert "lettice_boy_boots" in content.visit_by_id["lettice_son_walks"].request
    assert days["lettice_son_walks"] < days["echo_boy_myrtle"]


def _echo_day(gran: str, asked: tuple[tuple[str, str], ...] = (), cottage: str = "left", beats: int = 4) -> list[str]:
    """The lines of the first beats of Bryony's visit on the day after the funeral (day 75, morning), in the order
    they come, when her keeping of Gran ended as `gran` ("unmet" when it never came), `asked` is who asked for what, and
    the cottage's keeping ended as `cottage`."""
    world = shipped().world()
    state = replace(engine.State(seed=0, day=75, slot=engine.Slot.MORNING, hours_left=4, turn=0), beat=0, asked=asked,
                    results=(("bryony_keep_gran", gran), ("bryony_keep_cottage", cottage)))
    seen: list[str] = []
    for _ in range(beats):
        view = counter_view(state, world)
        if view is None:
            break
        seen += [x.id for x in view.lines if x.id not in seen]
        state = engine.apply(state, engine.Next(), world)
    assert seen
    return seen


GRAN_ECHO = ["echo_gran_refused_unsaid", "echo_gran_never_knew"]
GRAN_LAPSED = {"bryony": "echo_gran_lapsed_asked", "shop": "echo_gran_lapsed_offered"}
GRAN_BURIED = {"bryony": "echo_gran_lapsed_asked_buried", "shop": "echo_gran_lapsed_offered_buried"}
"""Her lapsed keeping said beside a kept cottage, where her word on the funeral follows, and said with the burial in it
on every other cottage ending."""
GRAN_ALL = {*GRAN_LAPSED.values(), *GRAN_BURIED.values()}


@pytest.mark.parametrize("gran", ["declined", "left"])
def test_the_funeral_day_remembers_a_keeping_she_asked_for_and_was_not_given(gran: str) -> None:
    ids = _echo_day(gran)
    assert ids.index("echo_bryony_in_black") < ids.index(GRAN_ECHO[0]) and ids.index(GRAN_ECHO[0]) + 1 == ids.index(GRAN_ECHO[1])
    assert not GRAN_ALL & set(ids)


@pytest.mark.parametrize("asker", ["bryony", "shop"])
def test_a_lapsed_keeping_is_said_as_a_yes_not_done_with_no_unsaid_line(asker: str) -> None:
    ids = _echo_day("none", (("gran", asker),))
    assert ids.index("echo_bryony_in_black") < ids.index(GRAN_BURIED[asker])
    assert not (set(GRAN_ECHO) | GRAN_ALL - {GRAN_BURIED[asker]}) & set(ids)
    assert ids.count("echo_bryony_in_black") == 1


@pytest.mark.parametrize("gran,asked", [("gran_kept", (("gran", "bryony"),)), ("unmet", ())])
def test_a_kept_or_unreached_keeping_has_no_such_line(gran: str, asked: tuple[tuple[str, str], ...]) -> None:
    assert not (set(GRAN_ECHO) | GRAN_ALL) & set(_echo_day(gran, asked))


def test_a_lapsed_keeping_beside_a_kept_cottage_is_read_by_who_asked_for_gran() -> None:
    ids = _echo_day("none", (("gran", "shop"), ("cottage", "bryony")), "cottage_kept")
    assert GRAN_LAPSED["shop"] in ids and not GRAN_ALL - {GRAN_LAPSED["shop"]} & set(ids)
    ids = _echo_day("none", (("gran", "bryony"), ("cottage", "bryony")), "cottage_kept")
    assert GRAN_LAPSED["bryony"] in ids and not GRAN_ALL - {GRAN_LAPSED["bryony"]} & set(ids)


@pytest.mark.parametrize("cottage", ["cottage_kept", "cottage_kept_latch"])
@pytest.mark.parametrize("asker", ["bryony", "shop"])
def test_a_kept_cottage_leaves_the_burial_to_her_word_at_the_funeral(asker: str, cottage: str) -> None:
    ids = _echo_day("none", (("gran", asker), ("cottage", "bryony")), cottage, beats=6)
    assert ids.index(GRAN_LAPSED[asker]) < ids.index("bryony_after_funeral") and not set(GRAN_BURIED.values()) & set(ids)


@pytest.mark.parametrize("cottage", ["declined", "left", "none"])
@pytest.mark.parametrize("asker", ["bryony", "shop"])
def test_any_other_cottage_ending_has_the_burial_in_the_lapse_line(asker: str, cottage: str) -> None:
    ids = _echo_day("none", (("gran", asker), ("cottage", "bryony")), cottage, beats=6)
    assert GRAN_BURIED[asker] in ids and "bryony_after_funeral" not in ids and not set(GRAN_LAPSED.values()) & set(ids)


def test_a_lapsed_cottage_asks_for_the_key_after_the_neighbours_and_gran() -> None:
    ids = _echo_day("none", (("gran", "bryony"), ("cottage", "bryony")), "none")
    assert ids.index("echo_cottage_unkept") < ids.index(GRAN_BURIED["bryony"]) < ids.index("echo_cottage_lapsed_said")
    assert "echo_cottage_lapsed_said" not in _echo_day("none", (("gran", "bryony"), ("cottage", "bryony")), "left")


JOSIAH_ECHOES = ("echo_josiah_shawl_lapsed", "echo_shawl_promise_lapsed")
"""What Josiah says on day 275 of a shawl let go: the ask put off (`left`), and the promise let lapse (`none`, always owed)."""


@pytest.mark.parametrize(("standing", "said"), [("left", ["echo_josiah_shawl_lapsed"]), ("none", ["echo_shawl_promise_lapsed"]),
                                                ("declined", []), ("shawl_called", [])])
def test_a_shawl_let_go_is_said_once_by_the_way_it_went(standing: str, said: list[str]) -> None:
    world = shipped().world()
    state = replace(engine.State(seed=0, day=275, slot=engine.Slot.AFTERNOON, hours_left=4, turn=0), results=(("josiah_shawl", standing),))
    assert all(e in _slot(275, "afternoon") for e in JOSIAH_ECHOES)
    assert [e for e in JOSIAH_ECHOES if comes(state, world, e)] == said
