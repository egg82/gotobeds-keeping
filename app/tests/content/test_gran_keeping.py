"""Bryony asking to keep Gran, as shipped (story bible, "Bryony Teale", visit 3, and "Never asked, never owed"): before
she finishes asking, the player may let her finish or ask for it themself. Either way Gran is kept and threaded at night
for the usual years; only who asked differs, and that is recorded."""
import pytest

from gotobeds_app.services import shipped
from gotobeds_app.engine import (
    Choose, EndSlot, Next, Refused, Serve, State, Terms, Thread, World, apply, counter, never_asked, new_game, night_work,
    years_spent,
)
from gotobeds_app.minigames.ring import check_case, winners

from tests.content.customers.story_world import story_world
from tests.guided import unheld

LIB = shipped()
VISIT = "bryony_keep_gran"


def at_counter(world: World, renew_kit: bool = False) -> State:
    """Every earlier beat let go (Wat's renewal promised and threaded when `renew_kit`), until Bryony is asking."""
    state = new_game(1, world)
    while counter(state, world) != VISIT:
        if renew_kit and counter(state, world) == "wat_kit_renewal":
            state = apply(apply(state, Serve("wat_kit_renewal", "keeping_slack", "renew"), world), Terms("wat_kit_renewal", "wat_nothing"), world)
        elif renew_kit and state.slot.value == "night" and night_work(state, world):
            state = apply(state, Thread("wat_kit_renewal", ("tooth", "bit", "feather", "grass")), world)
        else:
            state = apply(state, unheld(state, world, EndSlot()), world)
    return state


def to_night(state: State, world: World) -> State:
    while state.slot.value != "night":
        state = apply(state, EndSlot(), world)
    return state


def winning_ring() -> tuple[str, ...]:
    [won] = winners(LIB.threadings["gran_keeping"])
    return won.charms


def test_she_comes_after_wats_renewal_is_due_and_asks_with_two_picks() -> None:
    visit = next(v for v in LIB.content.visits if v.id == VISIT)
    [day] = [d.day for d in LIB.content.days.played if any(VISIT in b for b in d.beats.values())]
    [wat] = [d.day for d in LIB.content.days.played if any("wat_kit_renewal" in b for b in d.beats.values())]
    assert visit.kind == "ask" and visit.due_in_days == 7 and day > wat + 3
    assert [p.outcome for p in visit.picks] == ["bryony_asked", "you_asked"]
    assert {o: (r.works, r.asker, r.meets) for o, r in visit.on_outcome.items()} == {
        "bryony_asked": ("gran", "bryony", "request"), "you_asked": ("gran", "shop", "request")}


def test_the_picks_come_before_she_finishes_and_only_hers_shows_the_sign() -> None:
    visit = next(v for v in LIB.content.visits if v.id == VISIT)
    lines = {x.id: x for x in LIB.content.lines}
    assert lines[visit.opening[-1]].speaker == "bryony"
    hers, yours = visit.picks
    assert [lines[x].speaker for x in hers.lines] == ["bryony", "shop"]
    assert [lines[x].speaker for x in yours.lines] == ["shop", "bryony"]
    assert "gran_button_cold" in hers.lines and "gran_button_cold" not in yours.lines


def test_grans_threading_adds_a_fourth_place_and_has_one_winner() -> None:
    case = LIB.threadings["gran_keeping"]
    check = check_case(case)
    assert check.ok and case.guide is None and case.places == 4 and len(check.winners) == 1


@pytest.mark.parametrize(("pick", "asker", "untied"), [("bryony_asked", "bryony", False), ("you_asked", "shop", True)])
def test_who_asked_is_recorded_and_gran_is_kept_for_the_usual_years(pick: str, asker: str, untied: bool) -> None:
    world = story_world(LIB)
    state = at_counter(world)
    assert never_asked(state, "bryony")
    chosen = apply(apply(state, Choose(VISIT, pick), world), Terms(VISIT, "bryony_nothing"), world)
    assert chosen.asked == (("gran", asker),) and never_asked(chosen, "bryony") is untied
    assert counter(chosen, world) is None and [(o.visit, o.works, o.outcome) for o in chosen.ledger] == [(VISIT, "gran", pick)]
    night = to_night(chosen, world)
    [work] = night_work(night, world)
    assert (work.ring, work.years, work.refused) == ("gran", 3, None)
    tied = apply(night, Thread(VISIT, winning_ring()), world)
    assert dict(tied.results)[VISIT] == "gran_kept" and years_spent(tied, world) == 3
    assert [h.ring for h in tied.wall] == ["kit", "gran"] and never_asked(tied, "bryony") is untied


def test_after_kits_renewal_grans_keeping_is_the_second_and_costs_four() -> None:
    world = LIB.world()
    state = at_counter(world, renew_kit=True)
    assert state.asked == (("kit", "wat"),) and years_spent(state, world) == 3
    night = to_night(apply(apply(state, Choose(VISIT, "you_asked"), world), Terms(VISIT, "bryony_nothing"), world), world)
    assert night_work(night, world)[0].years == 4
    assert years_spent(apply(night, Thread(VISIT, winning_ring()), world), world) == 7


def test_letting_her_go_promises_nothing_and_records_no_asking() -> None:
    world = LIB.world()
    gone = apply(at_counter(world), Next(), world)
    assert dict(gone.results)[VISIT] == "left" and gone.ledger == () and gone.asked == ()


@pytest.mark.parametrize(("command", "code"), [
    (Choose(VISIT, "nobody_asked"), "unknown_pick"), (Choose("wat_kit_renewal", "bryony_asked"), "not_here")])
def test_a_choice_the_visit_does_not_offer_is_refused(command: Choose, code: str) -> None:
    world = LIB.world()
    with pytest.raises(Refused) as e:
        apply(at_counter(world), command, world)
    assert e.value.reason == code
