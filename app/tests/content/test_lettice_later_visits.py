"""Lettice's later visits as shipped (story bible, "Lettice Crane", visits 3 and 4, her offer and Jory's return): her boy
is awake when he walks to the second post; the forgetting of her brother is the forgetting's guided First and spends the
shopkeeper's first memory; only then does Jory knock at the inn, a counter job; Ivy's fading face is its sign; a close
Lettice offers the two cups, and saying you will drink from the second finishes her way, while giving them back closes it; and a wary one passes on her gossip a visit late. Each test starts on
the visit's day, since walking there costs the whole spring."""
from gotobeds_app.services import shipped
from gotobeds_app.engine import Burn, Choose, EndSlot, Next, State, apply, band, counter, forget_work, list_names, reach, trust
from gotobeds_app.minigames.diagnosis import check_case
from tests.content.test_wat_later_visits import beats_at_counter, morning, noon, serve, to_night

from tests.content.customers.story_world import story_world

LIB = shipped()
WORLD = story_world(LIB)
DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
VISITS = {v.id: v for v in LIB.content.visits}
BURNT = (("lettice_forget", "brother_burnt"),)
MADE = (("sleep_tea", 3), ("salt_eel", 1))


def test_the_visits_fall_on_the_year_plans_days_with_the_bibles_deadlines() -> None:
    assert [DAYS[b] for b in ("lettice_son_walks", "lettice_forget", "lettice_cobb_gossip", "jory_knocks",
                              "lettice_cobb_late", "ivy_cant_picture", "lettice_offers_cups")] == [30, 44, 44, 54, 54, 121, 121]
    assert [VISITS[v].due_in_days for v in ("lettice_son_walks", "lettice_forget", "jory_knocks")] == [5, 7, 2]
    assert [check_case(LIB.cases[c]).ok for c in ("lettice_son_walks", "jory_sober")] == [True, True]


def test_her_boy_is_awake_and_saying_so_meets_the_real_problem() -> None:
    win = next(w for w in check_case(LIB.cases["lettice_son_walks"]).winners if w.remedy == "tell_awake")
    state = serve(morning(30), "lettice_son_walks", win.remedy)
    assert dict(state.results)["lettice_son_walks"] == "boy_awake" and trust(state, "lettice") == 2
    assert "lettice_boy_reeds" in dict(state.learned)


def test_sleep_tea_for_the_boy_is_owed_and_a_lapse_leaves_an_even_lettice_wary() -> None:
    owed = serve(morning(30), "lettice_son_walks", "bedtime_tea")
    assert [o.owes for o in owed.ledger] == ["sleep_tea"]
    handed = serve(morning(30, stock=(("sleep_tea", 1),)), "lettice_son_walks", "bedtime_tea")  # she takes it then
    assert dict(handed.results)["lettice_son_walks"] == "boy_sleep_tea" and trust(handed, "lettice") == 1
    lapsed = apply(to_night(morning(35, ledger=owed.ledger)), EndSlot(), WORLD)
    assert lapsed.day > 35 and dict(lapsed.results)["lettice_son_walks"] == "none"
    assert (trust(lapsed, "lettice"), band(lapsed, "lettice")) == (-1, "wary")


def test_a_wary_lettice_tells_cobbs_news_only_a_visit_later() -> None:
    hooked = (("lettice_hook", "seen"),)
    assert beats_at_counter(morning(44, trust=(("lettice", 0),), results=hooked)) == ["lettice_forget", "lettice_cobb_gossip"]
    assert beats_at_counter(morning(44, trust=(("lettice", -1),), results=hooked)) == ["lettice_forget"]
    told = (("lettice_cobb_gossip", "seen"),)
    assert "lettice_cobb_late" in beats_at_counter(morning(54, trust=(("lettice", -1),)))
    assert "lettice_cobb_late" not in beats_at_counter(morning(54, trust=(("lettice", -1),), results=told))
    assert "lettice_cobb_late" not in beats_at_counter(morning(54, trust=(("lettice", 0),)))


def test_forgetting_her_brother_is_the_guided_first_and_spends_the_named_memory() -> None:
    state = apply(morning(44, made=MADE, stock=(("bog_myrtle", 1), ("sage", 1))), Choose("lettice_forget", "lettice_forget_owed"), WORLD)
    night = to_night(state)
    [work] = forget_work(night, WORLD)
    assert (work.forgetting, work.fewest, work.blanks[0], work.refused) == ("lettice_brother", 1, "sleep_tea", None)
    assert LIB.forgettings["lettice_brother"].guide is not None
    burnt = apply(night, Burn("lettice_forget", "door", None, "door_son"), WORLD)
    assert dict(burnt.results)["lettice_forget"] == "brother_burnt" and burnt.forgotten == ("sleep_tea",)
    assert (burnt.held("sage"), burnt.held("bog_myrtle")) == (0, 0), "her door's sage and her boy's bog myrtle are bound in, so both are spent"
    assert trust(burnt, "lettice") == 1 and "lettice_forgot" in dict(burnt.learned)
    assert list_names(burnt, WORLD) == (), "a forgetting is not letting go, so it writes no name on Ebba's list"


def test_jory_knocks_only_once_she_has_forgotten_him_and_sleeping_it_off_sobers_him() -> None:
    assert "jory_knocks" not in beats_at_counter(morning(54))
    assert "jory_knocks" in beats_at_counter(morning(54, results=BURNT))
    [win] = check_case(LIB.cases["jory_sober"]).winners
    owed = serve(morning(54, results=BURNT), "jory_knocks", win.remedy)
    assert [o.owes for o in owed.ledger] == ["sleep_tea"] and owed.wall == ()
    done = serve(morning(54, results=BURNT, stock=(("sleep_tea", 1),)), "jory_knocks", win.remedy)  # he takes it then
    assert dict(done.results)["jory_knocks"] == "jory_sleeps" and "lettice_stranger" in dict(done.learned)


def test_ivys_fading_face_is_a_sign_of_the_forgetting_alone() -> None:
    assert beats_at_counter(morning(121, results=BURNT)) == ["ivy_cant_picture"]
    assert beats_at_counter(morning(121)) == []


def _cups(pick: str | None) -> State:
    """Day 121's afternoon with a close Lettice's cups at the counter, then `pick` taken (None: the slot ended unanswered)."""
    state = noon(121, trust=(("lettice", 3),))
    while counter(state, WORLD) != "lettice_offers_cups":
        state = apply(state, Next(), WORLD)
    return apply(state, EndSlot() if pick is None else Choose("lettice_offers_cups", pick), WORLD)


def test_a_close_lettice_offers_the_two_cups_and_saying_you_will_drink_finishes_her_way() -> None:
    before = reach(morning(44, made=MADE, trust=(("lettice", 2),)), WORLD, "lettice")
    assert before is not None and (before.open, before.risk) == (True, None), \
        "her cups wait on close to day 275, and her bundle on day 247 can still bring it: no visit before is a last chance"
    kept = _cups("cups_kept")
    assert dict(kept.results)["lettice_offers_cups"] == "cups_kept" and "lettice_way_cups" in dict(kept.learned)
    assert trust(kept, "lettice") == 3, "the promise moves no trust, as the offer never did"
    done = reach(kept, WORLD, "lettice")
    assert done is not None and done.finished
    assert "lettice_offers_cups" not in dict(to_night(morning(121, trust=(("lettice", 2),))).results)


def test_giving_the_cups_back_closes_her_way_and_silence_leaves_her_one_more_asking() -> None:
    returned = _cups("cups_returned")
    assert dict(returned.results)["lettice_offers_cups"] == "cups_returned" and "lettice_way_cups" not in dict(returned.learned)
    closed = reach(returned, WORLD, "lettice")
    assert closed is not None and not closed.open and not closed.finished
    silent = _cups(None)
    assert dict(silent.results)["lettice_offers_cups"] == "left" and "lettice_way_cups" not in dict(silent.learned)
    still = reach(silent, WORLD, "lettice")
    assert still is not None and still.open, "she asks once more on day 149"


def _again(pick: str | None) -> State:
    """Day 149's afternoon after a silent day 121, with the cups at the counter again, then `pick` (None: silence)."""
    state = noon(149, trust=(("lettice", 3),), results=(("lettice_offers_cups", "left"),))
    while counter(state, WORLD) != "lettice_cups_again":
        state = apply(state, Next(), WORLD)
    return apply(state, EndSlot() if pick is None else Choose("lettice_cups_again", pick), WORLD)


def test_the_second_asking_finishes_her_way_on_a_yes_and_a_second_silence_is_final() -> None:
    kept = _again("cups_kept")
    assert "lettice_way_cups" in dict(kept.learned)
    finished = reach(kept, WORLD, "lettice")
    assert finished is not None and finished.finished
    for pick in ("cups_returned", None):
        closed = reach(_again(pick), WORLD, "lettice")
        assert closed is not None and not closed.open and not closed.finished, pick


def test_her_cups_wait_on_close_through_day_275_so_a_late_trust_is_still_asked() -> None:
    """The first asking waits (`waits_until`): a Lettice not close on day 121 brings the cups on the first played day
    after it where she is, here her bundle's afternoon on day 247; past day 275 she no longer does."""
    late = noon(247, trust=(("lettice", 3),))
    assert "lettice_offers_cups" in beats_at_counter(late)
    assert "lettice_offers_cups" not in beats_at_counter(noon(247, trust=(("lettice", 2),)))
    asked = noon(247, trust=(("lettice", 3),), results=(("lettice_offers_cups", "cups_returned"),))
    assert "lettice_offers_cups" not in beats_at_counter(asked), "once answered it never comes again"
    waiting = reach(morning(130, trust=(("lettice", 2),)), WORLD, "lettice")
    assert waiting is not None and waiting.open, "her way stays open while the cups can still come"
