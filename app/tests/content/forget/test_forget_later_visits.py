"""The forgetting's later cases as shipped (#248): four regulars ask to forget, each only once Lettice's brother was burnt,
each a bundle with a wish that the burn may keep or lose. Each test starts on the visit's day, since walking there costs
the year."""
from dataclasses import replace
from typing import Any

from gotobeds_app.services import shipped
from gotobeds_app.engine import SLOT_HOURS, Burn, Choose, Decline, Hung, Next, Slot, State, apply, counter, forget_work, ring_state
from gotobeds_app.minigames import forget
from tests.content.customers.story_world import apart_from
from tests.content.test_wat_later_visits import beats_at_counter, morning, to_night

LIB = shipped()
WORLD = apart_from(LIB, ("lettice_smoke",)).world()  # first in day 247's afternoon, ahead of Hob: these are about Hob
DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
VISITS = {v.id: v for v in LIB.content.visits}
BURNT = (("lettice_forget", "brother_burnt"),)
MADE = (("sleep_tea", 4), ("salt_eel", 3), ("linctus", 2), ("cough_syrup", 1), ("reed_salve", 1))
BOUND = (("bog_myrtle", 3), ("sage", 1))
"""Enough for any of these bundles: each binds its one dry sage and two or three bog myrtle."""


def at(day: int, slot: Slot = Slot.AFTERNOON, **fields: Any) -> State:
    return replace(morning(day, **fields), slot=slot, hours_left=SLOT_HOURS[slot])


def burn(visit: str, pick: str, day: int, plan: tuple[str, str | None, str | None], **fields: Any) -> State:
    """`visit` taken at its day's counter and burnt at night by `plan`, the shopkeeper holding `MADE` and `BOUND`."""
    owed = apply(at(day, made=MADE, stock=BOUND, **fields), Choose(visit, pick), WORLD)
    return apply(to_night(owed), Burn(visit, *plan), WORLD)


def winners(case: str) -> tuple[tuple[str | None, ...], ...]:
    return tuple((p.light, p.wet, p.cut) for p in forget.check_case(LIB.forgettings[case]).winners)


def kept(case: str) -> list[tuple[str | None, str | None, str | None]]:
    """The winning plans that keep the case's wish."""
    c = LIB.forgettings[case]
    return [(p.light, p.wet, p.cut) for p in forget.winners(c) if forget.reading(c, p).verdict == "wish_kept"]


WILF = (("agnes_walks_home", "seen"), ("wilf_eels", "traded"))


def test_wilf_comes_on_day_79_once_lettice_was_forgotten_and_agnes_walked_home() -> None:
    assert (DAYS["wilf_forget"], DAYS["echo_wilf_forget"], VISITS["wilf_forget"].due_in_days) == (79, 89, 6)
    assert beats_at_counter(at(79, results=(*BURNT, *WILF))) == ["wilf_forget"]
    assert beats_at_counter(at(79, results=WILF)) == []
    assert beats_at_counter(at(79, results=BURNT)) == []


def test_wilfs_bundle_has_four_winners_and_only_one_keeps_the_first_eel() -> None:
    case = LIB.forgettings["wilf_agnes"]
    assert forget.check_case(case).ok and len(case.herbs) == 4
    assert len(winners("wilf_agnes")) == 4
    assert kept("wilf_agnes") == [("agnes", "trap", "agnes_eel")]


def test_keeping_the_first_eel_costs_two_memories_and_losing_it_costs_three() -> None:
    saved = burn("wilf_forget", "wilf_forget_owed", 79, ("agnes", "trap", "agnes_eel"), results=(*BURNT, *WILF))
    assert dict(saved.results)["wilf_forget"] == "wilf_eel_kept" and len(saved.forgotten) == 2
    lost = burn("wilf_forget", "wilf_forget_owed", 79, ("agnes", "trap", None), results=(*BURNT, *WILF))
    assert dict(lost.results)["wilf_forget"] == "wilf_eel_lost" and len(lost.forgotten) == 3
    assert "wilf_forgot" in dict(saved.learned) and "wilf_forgot" in dict(lost.learned)


def test_the_eel_he_kept_or_lost_is_answered_on_the_may_fair_morning() -> None:
    for result, shown in (("wilf_eel_kept", "wilf_forgot_kept"), ("wilf_eel_lost", "wilf_forgot_lost")):
        assert [b for b in beats_at_counter(morning(89, results=(("wilf_forget", result), ("wilf_eels", "traded")))) if b.startswith("wilf_forgot")] == [shown]


def test_turning_wilf_down_is_echoed_on_the_may_fair_morning() -> None:
    declined = apply(at(79, results=(*BURNT, *WILF)), Decline("wilf_forget"), WORLD)
    assert dict(declined.results)["wilf_forget"] == "declined"
    assert "echo_wilf_forget" in beats_at_counter(morning(89, results=declined.results))
    assert "echo_wilf_forget" not in beats_at_counter(morning(89, results=(("wilf_forget", "wilf_eel_kept"),)))


def test_the_listing_names_two_memories_as_the_fewest_for_wilf() -> None:
    owed = apply(at(79, made=MADE, stock=BOUND, results=(*BURNT, *WILF)), Choose("wilf_forget", "wilf_forget_owed"), WORLD)
    [work] = forget_work(to_night(owed), WORLD)
    assert (work.forgetting, work.fewest, work.refused) == ("wilf_agnes", 2, None)
    [bare] = forget_work(to_night(replace(owed, stock=())), WORLD)
    assert bare.refused == "not_in_stock", "his bundle binds a sage and two bog myrtle"


IVY = (("ivy_cant_picture", "seen"),)


def test_ivy_comes_on_day_124_once_lettice_was_forgotten_and_her_sign_was_seen() -> None:
    assert (DAYS["ivy_forget"], DAYS["echo_ivy_forget"], VISITS["ivy_forget"].due_in_days) == (124, 149, 10)
    assert beats_at_counter(at(124, results=(*BURNT, *IVY))) == ["ivy_forget"]
    assert beats_at_counter(at(124, results=IVY)) == []
    assert beats_at_counter(at(124, results=BURNT)) == []


def test_ivys_bundle_has_five_winners_and_two_keep_his_face() -> None:
    case = LIB.forgettings["ivy_husband"]
    assert forget.check_case(case).ok and len(case.herbs) == 4
    assert len(winners("ivy_husband")) == 5
    assert sorted(kept("ivy_husband")) == [("months", "face", "night_wed"), ("months", "wed", "months_face")]


def test_keeping_his_face_costs_two_memories_and_losing_it_three() -> None:
    saved = burn("ivy_forget", "ivy_forget_owed", 124, ("months", "wed", "months_face"), results=(*BURNT, *IVY))
    assert dict(saved.results)["ivy_forget"] == "ivy_face_kept" and len(saved.forgotten) == 2
    lost = burn("ivy_forget", "ivy_forget_owed", 124, ("months", "wed", None), results=(*BURNT, *IVY))
    assert dict(lost.results)["ivy_forget"] == "ivy_face_lost" and len(lost.forgotten) == 3
    assert "ivy_forgot" in dict(saved.learned)


def test_the_face_she_kept_or_lost_is_answered_on_day_149_and_turning_her_down_is_echoed() -> None:
    for result, shown in (("ivy_face_kept", "ivy_forgot_kept"), ("ivy_face_lost", "ivy_forgot_lost")):
        assert [b for b in beats_at_counter(morning(149, results=(("ivy_forget", result),))) if b.startswith("ivy_forgot")] == [shown]
    declined = apply(at(124, results=(*BURNT, *IVY)), Decline("ivy_forget"), WORLD)
    assert dict(declined.results)["ivy_forget"] == "declined"
    assert "echo_ivy_forget" in beats_at_counter(morning(149, results=declined.results))
    assert "echo_ivy_forget" not in beats_at_counter(morning(149, results=(("ivy_forget", "ivy_face_kept"),)))


TOM = (("list_bryony_tom", 54),)
"""Bryony's name on Ebba's list, written by her day-54 news that she told Tom no herself."""
TOLD = {"told on day 4": (("bryony_tom_cough", "bryony_told"),),
        "told on day 46": (("bryony_tom_cough", "none"), ("bryony_tom_again", "bryony_told_again")),
        "married": (("bryony_tom_cough", "bryony_settled"), ("bryony_tom_again", "bryony_settled_again"))}


def after_day_54(results: tuple[tuple[str, str], ...], burnt: tuple[tuple[str, str], ...] = ()) -> State:
    """Day 177's afternoon once day 54's morning, where Bryony says she called the wedding off, has been let go."""
    state = morning(54, results=results)
    while counter(state, WORLD) is not None:
        state = apply(state, Next(), WORLD)
    return at(177, results=(*burnt, *state.results), learned=state.learned)


def toms(state: State) -> list[str]:
    """The beats that come to the counter, but Mr Cobb's everyday bottle, which shares day 177's afternoon."""
    return [b for b in beats_at_counter(state) if b != "cobb_bottle"]


def test_tom_comes_on_day_177_after_either_route_where_bryony_tells_him_no_herself() -> None:
    assert (DAYS["tom_forget"], DAYS["echo_tom_forget"], VISITS["tom_forget"].due_in_days) == (177, 215, 10)
    came = {route: toms(after_day_54(r, BURNT)) for route, r in TOLD.items()}
    assert came == {"told on day 4": ["tom_forget"], "told on day 46": ["tom_forget"], "married": []}
    assert toms(after_day_54(TOLD["told on day 4"])) == []


def test_tom_does_not_come_after_gran_s_release_alone() -> None:
    freed = (("bryony_keep_gran", "gran_kept"), ("nan_undo_gran", "gran_freed"), *TOLD["married"])
    state = at(177, results=(*BURNT, *freed), learned=(("list_bryony_gran", 89),))
    assert toms(state) == []
    assert toms(replace(state, learned=(*state.learned, *TOM))) == ["tom_forget"], "the probe can see him"


def test_toms_bundle_has_five_winners_and_two_keep_the_summer_they_were_fifteen() -> None:
    case = LIB.forgettings["tom_bryony"]
    assert forget.check_case(case).ok and len(case.herbs) == 5
    assert len(winners("tom_bryony")) == 5
    assert sorted(kept("tom_bryony")) == [("day", "beds", "fair_summer"), ("day", "summer", "coat_beds")]


def test_keeping_the_summer_costs_three_memories_and_losing_it_four() -> None:
    saved = burn("tom_forget", "tom_forget_owed", 177, ("day", "beds", "fair_summer"), results=BURNT, learned=TOM)
    assert dict(saved.results)["tom_forget"] == "tom_summer_kept" and len(saved.forgotten) == 3
    lost = burn("tom_forget", "tom_forget_owed", 177, ("day", "beds", "coat_beds"), results=BURNT, learned=TOM)
    assert dict(lost.results)["tom_forget"] == "tom_summer_lost" and len(lost.forgotten) == 4
    assert "tom_forgot" in dict(saved.learned)


def test_the_summer_he_kept_or_lost_is_answered_on_day_215_and_turning_him_down_is_echoed() -> None:
    for result, shown in (("tom_summer_kept", "tom_forgot_kept"), ("tom_summer_lost", "tom_forgot_lost")):
        assert [b for b in beats_at_counter(morning(215, results=(("tom_forget", result),))) if b.startswith("tom_forgot")] == [shown]
    declined = apply(at(177, results=BURNT, learned=TOM), Decline("tom_forget"), WORLD)
    assert dict(declined.results)["tom_forget"] == "declined"
    assert "echo_tom_forget" in beats_at_counter(morning(215, results=declined.results))
    assert "echo_tom_forget" not in beats_at_counter(morning(215, results=(("tom_forget", "tom_summer_kept"),)))


MOSS = (("hob_moss", "moss_called"),)
ON_THE_WALL = (Hung("moss", None, ("hob",), called=("hob_moss", 164)),)


def test_hob_comes_on_day_247_only_once_moss_was_called_back_and_lettice_was_forgotten() -> None:
    assert (DAYS["hob_forget"], DAYS["echo_hob_forget"], VISITS["hob_forget"].due_in_days) == (247, 275, 10)
    assert beats_at_counter(at(247, results=(*BURNT, *MOSS))) == ["hob_forget"]
    assert beats_at_counter(at(247, results=MOSS)) == []
    assert beats_at_counter(at(247, results=(*BURNT, ("hob_moss", "declined")))) == []


def test_hobs_bundle_has_five_winners_and_two_keep_moss_as_a_pup() -> None:
    case = LIB.forgettings["hob_moss_gone"]
    assert forget.check_case(case).ok and len(case.herbs) == 5
    assert len(winners("hob_moss_gone")) == 5
    assert sorted(kept("hob_moss_gone")) == [("step", "dairy", "yard_pup"), ("step", "pup", "step_dairy")]


def test_forgetting_moss_frees_her_keeping_because_hob_is_its_only_holder() -> None:
    saved = burn("hob_forget", "hob_forget_owed", 247, ("step", "dairy", "yard_pup"), results=(*BURNT, *MOSS), wall=ON_THE_WALL)
    assert dict(saved.results)["hob_forget"] == "hob_pup_kept" and len(saved.forgotten) == 3
    assert saved.wall == () and saved.released == (("moss", "let_go"),) and ring_state(saved, "moss") == "let_go"
    lost = burn("hob_forget", "hob_forget_owed", 247, ("step", "dairy", None), results=(*BURNT, *MOSS), wall=ON_THE_WALL)
    assert dict(lost.results)["hob_forget"] == "hob_pup_lost" and len(lost.forgotten) == 4
    assert lost.released == (("moss", "let_go"),) and "hob_forgot" in dict(lost.learned)


def test_a_forgetting_that_is_only_owed_leaves_moss_on_the_wall() -> None:
    owed = apply(at(247, made=MADE, results=(*BURNT, *MOSS), wall=ON_THE_WALL), Choose("hob_forget", "hob_forget_owed"), WORLD)
    assert owed.wall == ON_THE_WALL and owed.released == ()
    declined = apply(at(247, results=(*BURNT, *MOSS), wall=ON_THE_WALL), Decline("hob_forget"), WORLD)
    assert declined.wall == ON_THE_WALL and declined.released == ()


def test_the_pup_he_kept_or_lost_is_answered_on_day_275_and_turning_him_down_is_echoed() -> None:
    for result, shown in (("hob_pup_kept", "hob_forgot_kept"), ("hob_pup_lost", "hob_forgot_lost")):
        assert [b for b in beats_at_counter(at(275, results=(("hob_forget", result),))) if b.startswith("hob_forgot")] == [shown]
    declined = apply(at(247, results=(*BURNT, *MOSS)), Decline("hob_forget"), WORLD)
    assert dict(declined.results)["hob_forget"] == "declined"
    assert "echo_hob_forget" in beats_at_counter(at(275, results=declined.results))
    assert "echo_hob_forget" not in beats_at_counter(at(275, results=(("hob_forget", "hob_pup_kept"),)))
