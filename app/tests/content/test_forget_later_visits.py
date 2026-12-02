"""The forgetting's later cases as shipped (#248): four regulars ask to forget, each only once Lettice's brother was burnt,
each a bundle with a wish that the burn may keep or lose. Each test starts on the visit's day, since walking there costs
the year."""
from dataclasses import replace

from gotobeds_app.services import shipped
from gotobeds_app.engine import SLOT_HOURS, Burn, Choose, Decline, Slot, State, apply, forget_work
from gotobeds_app.minigames import forget
from tests.content.test_wat_later_visits import beats_at_counter, morning, to_night

LIB = shipped()
WORLD = LIB.world()
DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
VISITS = {v.id: v for v in LIB.content.visits}
BURNT = (("lettice_forget", "brother_burnt"),)
MADE = (("sleep_tea", 4), ("salt_eel", 3), ("linctus", 2), ("cough_syrup", 1), ("reed_salve", 1))


def at(day: int, slot: Slot = Slot.AFTERNOON, **fields: object) -> State:
    return replace(morning(day, **fields), slot=slot, hours_left=SLOT_HOURS[slot])


def burn(visit: str, pick: str, day: int, plan: tuple[str, str | None, str | None], **fields: object) -> State:
    """`visit` taken at its day's counter and burnt at night by `plan`, the shopkeeper holding `MADE`."""
    owed = apply(at(day, made=MADE, **fields), Choose(visit, pick), WORLD)
    return apply(to_night(owed), Burn(visit, *plan), WORLD)


def winners(case: str) -> tuple[tuple[str | None, ...], ...]:
    return tuple((p.light, p.wet, p.cut) for p in forget.check_case(LIB.forgettings[case]).winners)


def kept(case: str) -> list[tuple[str, str | None, str | None]]:
    """The winning plans that keep the case's wish."""
    c = LIB.forgettings[case]
    return [(p.light, p.wet, p.cut) for p in forget.winners(c) if forget.reading(c, p).verdict == "wish_kept"]


WILF = (("agnes_walks_home", "seen"),)


def test_wilf_comes_on_day_80_once_lettice_was_forgotten_and_agnes_walked_home() -> None:
    assert (DAYS["wilf_forget"], DAYS["echo_wilf_forget"], VISITS["wilf_forget"].due_in_days) == (80, 89, 6)
    assert beats_at_counter(at(80, results=(*BURNT, *WILF))) == ["wilf_forget"]
    assert beats_at_counter(at(80, results=WILF)) == []
    assert beats_at_counter(at(80, results=BURNT)) == []


def test_wilfs_bundle_has_four_winners_and_only_one_keeps_the_first_eel() -> None:
    case = LIB.forgettings["wilf_agnes"]
    assert forget.check_case(case).ok and len(case.herbs) == 4
    assert len(winners("wilf_agnes")) == 4
    assert kept("wilf_agnes") == [("agnes", "trap", "agnes_eel")]


def test_keeping_the_first_eel_costs_two_memories_and_losing_it_costs_three() -> None:
    saved = burn("wilf_forget", "wilf_forget_owed", 80, ("agnes", "trap", "agnes_eel"), results=(*BURNT, *WILF))
    assert dict(saved.results)["wilf_forget"] == "wilf_eel_kept" and len(saved.forgotten) == 2
    lost = burn("wilf_forget", "wilf_forget_owed", 80, ("agnes", "trap", None), results=(*BURNT, *WILF))
    assert dict(lost.results)["wilf_forget"] == "wilf_eel_lost" and len(lost.forgotten) == 3
    assert "wilf_forgot" in dict(saved.learned) and "wilf_forgot" in dict(lost.learned)


def test_the_eel_he_kept_or_lost_is_answered_on_the_may_fair_morning() -> None:
    for result, shown in (("wilf_eel_kept", "wilf_forgot_kept"), ("wilf_eel_lost", "wilf_forgot_lost")):
        assert [b for b in beats_at_counter(morning(89, results=(("wilf_forget", result),))) if b.startswith("wilf_forgot")] == [shown]


def test_turning_wilf_down_is_echoed_on_the_may_fair_morning() -> None:
    declined = apply(at(80, results=(*BURNT, *WILF)), Decline("wilf_forget"), WORLD)
    assert dict(declined.results)["wilf_forget"] == "declined"
    assert "echo_wilf_forget" in beats_at_counter(morning(89, results=declined.results))
    assert "echo_wilf_forget" not in beats_at_counter(morning(89, results=(("wilf_forget", "wilf_eel_kept"),)))


def test_the_listing_names_two_memories_as_the_fewest_for_wilf() -> None:
    owed = apply(at(80, made=MADE, results=(*BURNT, *WILF)), Choose("wilf_forget", "wilf_forget_owed"), WORLD)
    [work] = forget_work(to_night(owed), WORLD)
    assert (work.forgetting, work.fewest, work.refused) == ("wilf_agnes", 2, None)
