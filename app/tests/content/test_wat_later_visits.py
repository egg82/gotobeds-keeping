"""Wat's later visits as shipped (story bible, "Wat Fenner", visits 3 and 4 and his offer): nothing lets Kit grow while
kept, so the answer at the third visit is releasing him, and he goes to the May fair growing; kept, he coughs again by
the fourth, and Wat goes away with Saltcote, which the endings read off the visit's result, or with an easy end, letting
him go; and a Wat who trusts the shop teaches the calling back, its guided First, where one who doesn't sends word by
Josiah, or, if his trust is close by his fourth visit's day, offers it that afternoon (the second chance, #268), after he
has called back for the sleep tea an easy end set aside for him. Each test starts from a state on the visit's day,
since walking there costs the whole spring."""
from dataclasses import replace

from gotobeds_app.content.offers.second_chance import check_second_chances
from gotobeds_app.services import shipped
from gotobeds_app.engine import (
    SLOT_HOURS, CallBack, Choose, EndSlot, HandOver, Hung, Next, Serve, SetAside, Slot, State, Terms, Unthread, When, apply,
    call_work, counter, holds, release_work, when_of,
)
from gotobeds_app.content.unthreadings import hanging
from gotobeds_app.engine.endings.fixed import fate_written
from gotobeds_app.engine.passing.stood import stands
from gotobeds_app.engine.standing.ways import reach
from gotobeds_app.minigames.ring import unthread

LIB = shipped()
WORLD = LIB.world()
DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
VISITS = {v.id: v for v in LIB.content.visits}


def morning(day: int, **fields: object) -> State:
    return replace(State(seed=1, day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0), **fields)


def noon(day: int, **fields: object) -> State:
    return replace(morning(day, **fields), slot=Slot.AFTERNOON)


def beats_at_counter(state: State) -> list[str]:
    out: list[str] = []
    while (beat := counter(state, WORLD)) is not None:
        out.append(beat)
        state = apply(state, Next(), WORLD)
    return out


def to_night(state: State) -> State:
    while state.slot is not Slot.NIGHT:
        state = apply(state, Next() if counter(state, WORLD) else EndSlot(), WORLD)
    return state


def _condition(visit: str, remedy: str) -> str:
    case = LIB.cases[VISITS[visit].case or ""]
    return next(c for c, rs in case.treats.items() if remedy in rs)


def serve(state: State, visit: str, remedy: str) -> State:
    return apply(state, Serve(visit, _condition(visit, remedy), remedy), WORLD)


KIT = Hung("kit", 240, ("wat",))


def test_the_visits_fall_on_the_year_plans_days() -> None:
    assert [DAYS[b] for b in ("wat_kit_grow", "kit_fair_growing", "kit_fair_as_was", "wat_teaches_calling",
                              "josiah_wat_coldhythe", "wat_kit_cough")] == [81, 89, 89, 150, 150, 246]
    assert [VISITS[v].due_in_days for v in ("wat_kit_grow", "wat_teaches_calling", "wat_kit_cough")] == [5, 3, 4]


def test_releasing_kit_ends_his_keeping_writes_wats_name_and_he_goes_to_the_fair_growing() -> None:
    asked = serve(morning(81, wall=(KIT,)), "wat_kit_grow", "release_kit")
    state = to_night(apply(asked, Terms("wat_kit_grow", "wat_nothing"), WORLD))
    state = apply(state, Unthread("wat_kit_grow", ("lead", "grass")), WORLD)
    assert all(h.ring != "kit" for h in state.wall) and ("kit", "released") in state.released
    assert dict(state.results)["wat_kit_grow"] == "kit_grows" and "list_wat_grows" in dict(state.learned)
    fair = morning(89, results=state.results)
    assert "kit_fair_growing" in beats_at_counter(fair) and "kit_fair_as_was" not in beats_at_counter(fair)


def test_kept_through_the_third_visit_kit_goes_to_the_fair_as_he_was_and_wat_comes_back_in_october() -> None:
    for result in ("none", "wat_tonic", "wat_settled"):
        results = (("wat_kit_grow", result),)
        assert beats_at_counter(morning(89, results=results))[0] == "kit_fair_as_was"
        assert holds(morning(246, results=results), WORLD, when_of(WORLD, "wat_kit_cough"))
    assert not holds(morning(246, results=(("wat_kit_grow", "kit_grows"),)), WORLD, when_of(WORLD, "wat_kit_cough"))


def test_saltcote_is_the_visits_result_and_leaves_the_ring_where_it_was() -> None:
    renewed = replace(KIT, due=240 + 365)
    state = serve(morning(246, results=(("wat_kit_grow", "wat_tonic"),), wall=(renewed,)), "wat_kit_cough", "saltcote_kit")
    assert dict(state.results)["wat_kit_cough"] == "kit_to_saltcote" and "wat_kit_saltcote" in dict(state.learned)
    assert state.wall == (renewed,) and "list_wat_easy_end" not in dict(state.learned)


def test_an_easy_end_owes_sleep_tea_and_its_hand_over_lets_kit_go_whether_or_not_his_ring_still_hung() -> None:
    for wall in ((replace(KIT, due=240 + 365),), ()):
        start = morning(246, results=(("wat_kit_grow", "none"),), wall=wall, stock=(("sleep_tea", 1),))
        owed = serve(start, "wat_kit_cough", "easy_end_kit")
        assert [o.owes for o in owed.ledger] == ["sleep_tea"] and owed.wall == wall
        state = apply(owed, HandOver("wat_kit_cough"), WORLD)
        assert dict(state.results)["wat_kit_cough"] == "wat_easy_end" and "list_wat_easy_end" in dict(state.learned)
        assert state.wall == () and (bool(wall) == (("kit", "let_go") in state.released)) and state.held("sleep_tea") == 0


def test_a_trusted_wat_teaches_the_calling_back_and_that_finishes_his_way() -> None:
    state = morning(150, trust=(("wat", 3),))
    assert beats_at_counter(state) == ["wat_teaches_calling"]
    state = apply(state, Choose("wat_teaches_calling", "wat_teaches"), WORLD)
    assert [o.calls for o in state.ledger] == ["wat_browband"] and "wat_way_taught" in dict(state.learned)
    done = reach(state, WORLD, "wat")
    assert done is not None and done.finished
    state = apply(to_night(state), CallBack("wat_teaches_calling", ("water", "honey")), WORLD)
    [band] = [h for h in state.wall if h.ring == "browband"]
    assert band.due is None and band.called == ("wat_browband", 150) and (150, "calling_back") in state.workings


def test_a_wat_who_does_not_trust_the_shop_sends_word_by_josiah_instead() -> None:
    for trust in (2, -1):
        assert beats_at_counter(morning(150, trust=(("wat", trust),))) == ["josiah_wat_coldhythe"]


BAND = ("water", "honey")
FIRST, AGAIN = "wat_teaches_calling", "wat_teaches_again"
CONTENT = LIB.content
ENDING_DAY = CONTENT.endings.day if CONTENT.endings is not None else 0


def way_open(state: State) -> bool:
    found = reach(state, WORLD, "wat")
    assert found is not None
    return found.open


def test_a_wat_who_was_not_close_on_day_150_but_is_by_his_fourth_visit_teaches_then() -> None:
    assert beats_at_counter(morning(150, trust=(("wat", 2),))) == ["josiah_wat_coldhythe"]
    state = noon(246, trust=(("wat", 3),))
    assert beats_at_counter(state) == [AGAIN]
    state = apply(state, Choose(AGAIN, "wat_teaches"), WORLD)
    assert [o.calls for o in state.ledger] == ["wat_browband"] and "wat_way_taught" in dict(state.learned)
    assert stands(state, WORLD, FIRST) == "owed"
    done = reach(state, WORLD, "wat")
    assert done is not None and done.finished
    state = apply(to_night(state), CallBack(AGAIN, BAND), WORLD)
    [band] = [h for h in state.wall if h.ring == "browband"]
    assert band.called == ("wat_browband", 246) and (246, "calling_back") in state.workings


def test_a_wat_whose_trust_never_reaches_close_offers_nothing_and_the_way_closes() -> None:
    for wat in (2, -1):
        assert beats_at_counter(noon(246, trust=(("wat", wat),))) == []
        assert not way_open(morning(247, trust=(("wat", wat),)))


def test_the_way_stays_open_while_his_return_for_the_tea_can_still_bring_his_trust_to_close() -> None:
    start = morning(246, trust=(("wat", 2),), results=(("wat_kit_grow", "none"),), stock=(("sleep_tea", 1),))
    owed = serve(start, "wat_kit_cough", "easy_end_kit")
    aside = apply(owed, SetAside("wat_kit_cough"), WORLD)
    back = apply(aside, EndSlot(), WORLD)
    assert counter(back, WORLD) == "wat_back_for_tea" and counter(apply(back, Next(), WORLD), WORLD) == AGAIN
    assert way_open(start) and way_open(owed) and way_open(aside)


def test_setting_the_tea_aside_during_ebbas_report_leaves_it_there_and_brings_his_return_then_his_offer_after_noon() -> None:
    reported = ((31, "releasing"), (42, "keeping"), (44, "keeping"), (46, "keeping"), (125, "releasing"),
                (176, "releasing"), (240, "keeping"))  # the seed 1 run's workings: her fifth post's report is due
    start = morning(246, trust=(("bryony", 4),), results=(("wat_kit_grow", "wat_tonic"),), workings=reported,
                    wall=(KIT,), stock=(("sleep_tea", 1),))
    owed = serve(start, "wat_kit_cough", "easy_end_kit")
    assert counter(owed, WORLD) == "ebba_post_5"
    aside = apply(owed, SetAside("wat_kit_cough"), WORLD)
    assert beats_at_counter(aside) == ["ebba_post_5", "ebba_gauge"]
    while counter(aside, WORLD) is not None:
        aside = apply(aside, Next(), WORLD)
    assert beats_at_counter(apply(aside, EndSlot(), WORLD)) == ["wat_back_for_tea", AGAIN]


def test_the_last_chance_date_is_the_morning_his_second_offer_comes_not_kits_due_day() -> None:
    start = morning(246, trust=(("wat", 2),), results=(("wat_kit_grow", "none"),), stock=(("sleep_tea", 1),))
    shown = reach(start, WORLD, "wat")
    assert shown is not None and (shown.risk, shown.by) == ("wat_kit_cough", 246)
    kept_back = to_night(serve(start, "wat_kit_cough", "easy_end_kit"))
    assert [o.visit for o in kept_back.ledger] == ["wat_kit_cough"] and not way_open(kept_back)


def test_the_last_chance_ends_with_that_day_since_his_offer_comes_in_its_afternoon() -> None:
    start = morning(246, trust=(("wat", 2),), results=(("wat_kit_grow", "none"),), stock=(("sleep_tea", 1),))
    shown = reach(start, WORLD, "wat")
    assert shown is not None and (shown.by, shown.slot) == (246, None)


def test_trust_lost_since_day_150_loses_it_as_before() -> None:
    assert beats_at_counter(noon(246, trust=(("wat", 1),), results=((FIRST, "left"),))) == []


def test_it_comes_only_while_the_first_offer_was_never_taken_or_turned_down() -> None:
    for result, comes in (("left", True), ("declined", False), ("none", False), ("browband_called", False)):
        state = noon(246, trust=(("wat", 3),), results=((FIRST, result),))
        assert (beats_at_counter(state) == [AGAIN]) == comes, result


def test_the_late_first_lapses_and_stays_on_the_night_listing_through_day_255() -> None:
    state = apply(noon(246, trust=(("wat", 3),)), Choose(AGAIN, "wat_teaches"), WORLD)
    while state.day < 250:
        state = apply(state, Next() if counter(state, WORLD) else EndSlot(), WORLD)
    assert state.ledger == () and dict(state.results)[AGAIN] == "none"
    night = replace(state, slot=Slot.NIGHT, hours_left=SLOT_HOURS[Slot.NIGHT], beat=0)
    assert [w.refused for w in call_work(replace(night, day=255), WORLD)] == [None]
    assert call_work(replace(night, day=256), WORLD) == ()
    late = apply(replace(night, day=252), CallBack(AGAIN, BAND), WORLD)
    assert stands(late, WORLD, FIRST) == "browband_called"


def test_a_late_teaching_skips_the_dog_and_the_way_stays_open_for_it_beforehand() -> None:
    assert DAYS["hob_moss"] < DAYS[AGAIN] and DAYS["bryony_reed_cuts"] < DAYS[AGAIN]
    assert DAYS[AGAIN] == DAYS["wat_kit_cough"] and DAYS[AGAIN] < ENDING_DAY
    assert way_open(morning(200, trust=(("wat", 3),)))


AGAIN_AT = next(i for i, v in enumerate(CONTENT.visits) if v.id == AGAIN)


def broken(**fields: object) -> list[tuple[str, str]]:
    visits = list(CONTENT.visits)
    visits[AGAIN_AT] = replace(visits[AGAIN_AT], **fields)
    return [(p.where, p.reason) for p in check_second_chances(replace(CONTENT, visits=tuple(visits)))]


def waiting(*states: str) -> When:
    """The shipped `when` with its condition on the first offer naming `states`."""
    again = CONTENT.visits[AGAIN_AT]
    assert again.when is not None
    trust = tuple(c for c in again.when.conditions if c.trust is not None)
    return When("wat_teaches_calling", states, also=trust)


def test_the_shipped_second_chance_passes() -> None:
    assert check_second_chances(CONTENT) == ()


def test_each_way_of_breaking_one_is_named() -> None:
    at = f"visits[{AGAIN_AT}]"
    assert broken(second_chance_of="nobody") == [(f"{at}.second_chance_of", "unknown_id")]
    assert (f"{at}.second_chance_of", "not_a_second_chance") in broken(second_chance_of="bryony_keep_gran")
    assert (at, "second_chance_too_soon") in broken(second_chance_of="wat_kit_cough")
    assert broken(unannounced=False) == [(f"{at}.unannounced", "second_chance_unannounced")]
    assert broken(when=waiting("unmet", "left", "owed")) == [(f"{at}.when", "second_chance_when")]
    assert broken(when=waiting()) == [(f"{at}.when", "second_chance_when")]

GROW, GROW_AGAIN, FAIR = "wat_kit_grow", "wat_kit_again", 89
"""Wat 3's make-up (#310): on the May fair's morning, after Kit has run past in last year's boots, Wat asks again when Wat
3 was let go or answered with a remedy, never after a refusal; releasing Kit then lets him grow and writes Wat's name."""


def test_it_comes_on_the_fair_morning_after_kit_runs_past_only_when_wat_3_was_missed():
    for result, comes in (("none", True), ("wat_tonic", True), ("wat_settled", True), ("kit_grows", False),
                          ("declined", False)):
        seen = beats_at_counter(morning(FAIR, results=((GROW, result),)))
        assert (GROW_AGAIN in seen) == comes, result
        if comes:
            assert seen.index("kit_fair_as_was") < seen.index(GROW_AGAIN), "Wat comes in after Kit runs past"


def test_releasing_kit_then_lets_him_grow_writes_wat_s_name_and_keeps_the_cough_away():
    state = morning(FAIR, results=((GROW, "none"),))
    while counter(state, WORLD) != GROW_AGAIN:
        state = apply(state, Next(), WORLD)
    state = apply(state, Choose(GROW_AGAIN, GROW_AGAIN), WORLD)
    assert [o.releases for o in state.ledger] == ["kit_whole"] and stands(state, WORLD, GROW) == "owed"
    state = replace(state, slot=Slot.NIGHT, hours_left=SLOT_HOURS[Slot.NIGHT], beat=0)
    [work] = [w for w in release_work(state, WORLD) if w.refused is None]
    case = hanging(LIB.unthreadings[work.release].case, work.off, work.settled)
    state = apply(state, Unthread(work.visit, unthread.winners(case)[0]), WORLD)
    assert stands(state, WORLD, GROW) == "kit_grows" and fate_written(state, WORLD, "wat") == ("list_wat_grows",)
    assert not holds(state, WORLD, when_of(WORLD, "wat_kit_cough"))


def test_left_it_stands_as_left_and_kit_s_cough_still_comes():
    state = morning(246, results=((GROW, "none"), (GROW_AGAIN, "left")))
    assert stands(state, WORLD, GROW) == "left" and holds(state, WORLD, when_of(WORLD, "wat_kit_cough"))


def test_turned_down_it_is_echoed_in_the_next_chapter():
    seen = beats_at_counter(morning(120, results=((GROW, "none"), (GROW_AGAIN, "declined"))))
    assert "echo_wat_kit_again" in seen
    assert "echo_wat_kit_again" not in beats_at_counter(morning(120, results=((GROW, "none"), (GROW_AGAIN, "left"))))

