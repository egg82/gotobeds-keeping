"""The trust sources behind a mix's best play (docs/decisions/trust.md, "Every way and ending has two routes"): Bryony's
two early real problems and Wat's Kit release and easy end are worth more than a real problem usually is, and each of
Bryony's and Wat's early visits that can be missed has a later visit that comes only when it was missed, never after a
decline, and whose real problem is worth what the visit it makes up for is worth. Each test starts
from a state on the visit's day, since walking there costs the whole spring."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, Serve, Slot, State, apply, holds, trust, when_of
from gotobeds_app.services import shipped

LIB = shipped()
WORLD = LIB.world()
DAYS = {b: d.day for d in LIB.content.days.played for beats in d.beats.values() for b in beats}
VISITS = {v.id: v for v in LIB.content.visits}

SECOND_CHANCES = [
    ("bryony_friend_awake", 37, "bryony_gran_tired", ("none", "gran_tonic", "gran_cordial"), "bryony_sleep_tea"),
    ("wat_almswoman_chest", 59, "wat_sedge_rings", ("none",), "alms_release"),
    ("wat_kit_supper", 66, "wat_kit_renewal", ("none",), "wat_told"),
]


def morning(day: int, **fields: object) -> State:
    return replace(State(seed=1, day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0), **fields)


def serve(state: State, visit: str, remedy: str) -> State:
    case = LIB.cases[VISITS[visit].case or ""]
    condition = next(c for c, rs in case.treats.items() if remedy in rs)
    return apply(state, Serve(visit, condition, remedy), WORLD)


@pytest.mark.parametrize(("visit", "day", "missed", "states", "served"), SECOND_CHANCES)
def test_a_second_chance_comes_only_when_the_visit_it_makes_up_for_was_missed(
        visit: str, day: int, missed: str, states: tuple[str, ...], served: str) -> None:
    assert DAYS[visit] == day and DAYS[visit] > DAYS[missed] + (VISITS[missed].due_in_days or 0)
    when = when_of(WORLD, visit)
    for result in states:
        assert holds(morning(day, results=((missed, result),)), WORLD, when)
    assert not holds(morning(day, results=((missed, served),)), WORLD, when)
    assert not holds(morning(day, results=((missed, "declined"),)), WORLD, when), "a decline brings it back"
    assert not holds(morning(day), WORLD, when) or "none" in states


@pytest.mark.parametrize(("visit", "villager", "remedy", "outcome"), [
    ("bryony_friend_awake", "bryony", "say_her_sleep", "bryony_told_sleep"),
    ("wat_almswoman_chest", "wat", "fetch_nephew", "wat_fetches_nephew"),
    ("wat_kit_supper", "wat", "tell_kit_again", "wat_told_again"),
])
def test_the_real_problem_of_a_second_chance_is_met_at_the_counter_and_earns_what_its_original_does(
        visit: str, villager: str, remedy: str, outcome: str) -> None:
    missed, served = next((m, s) for v, _, m, _, s in SECOND_CHANCES if v == visit)
    state = serve(morning(DAYS[visit], results=((missed, "none"),)), visit, remedy)
    assert dict(state.results)[visit] == outcome and trust(state, villager) == worth(missed, served)


def worth(visit: str, outcome: str) -> int:
    return VISITS[visit].on_outcome[outcome].trust or 2


@pytest.mark.parametrize(("make_up", "met", "original", "released"), [
    ("bryony_friend_awake", "bryony_told_sleep", "bryony_gran_tired", "bryony_sleep_tea"),
    ("bryony_tom_again", "bryony_told_again", "bryony_tom_cough", "bryony_told"),
    ("wat_almswoman_chest", "wat_fetches_nephew", "wat_sedge_rings", "alms_release"),
    ("wat_kit_supper", "wat_told_again", "wat_kit_renewal", "wat_told"),
    ("wat_kit_again", "wat_kit_again", "wat_kit_grow", "wat_release_kit"),
    ("abner_years_again", "abner_years_again", "abner_maud_years", "abner_release_years"),
    ("lettice_coat_held", "coat_held", "lettice_dream", "lettice_confessed"),
])
def test_a_make_up_is_worth_what_the_visit_it_makes_up_for_is_worth(
        make_up: str, met: str, original: str, released: str) -> None:
    assert VISITS[make_up].on_outcome[met].meets == VISITS[original].on_outcome[released].meets == "real_problem"
    assert worth(make_up, met) == worth(original, released)


def test_bryonys_told_no_is_worth_four() -> None:
    assert trust(serve(morning(4), "bryony_tom_cough", "tonic_told"), "bryony") == 4


def test_releasing_kit_and_the_easy_end_are_worth_three_where_other_real_problems_are_worth_two() -> None:
    assert VISITS["wat_kit_grow"].on_outcome["wat_release_kit"].trust == 3
    assert VISITS["wat_kit_cough"].on_outcome["wat_easy_end"].trust == 3
    assert {r.trust for v in VISITS.values() for r in v.on_outcome.values() if r.trust} == {3, 4}
