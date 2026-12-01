"""Wat's later visits as shipped (story bible, "Wat Fenner", visits 3 and 4 and his offer): nothing lets Kit grow while
kept, so the answer at the third visit is releasing him, and he goes to the May fair growing; kept, he coughs again by
the fourth, and Wat goes away with Saltcote, which the endings read off the visit's result, or with an easy end, letting
him go; and a Wat who trusts the shop teaches the calling back, its guided First, where one who doesn't sends word by
Josiah. Each test starts from a state on the visit's day, since walking there costs the whole spring."""
from dataclasses import replace

from gotobeds_app.content import load_content
from gotobeds_app.engine import (
    SLOT_HOURS, CallBack, Choose, EndSlot, HandOver, Hung, Next, Serve, Slot, State, Terms, Unthread, apply, counter,
    holds, when_of,
)
from gotobeds_app.engine.standing.ways import reach

LIB = load_content()
WORLD = LIB.world()
DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
VISITS = {v.id: v for v in LIB.content.visits}


def morning(day: int, **fields: object) -> State:
    return replace(State(seed=1, day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0), **fields)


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
