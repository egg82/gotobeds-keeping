"""The browband First stays callable after its commission lapses (design ruling on #225): Wat leaves the band with the
shop, so the guided First is on the night listing, with no due day, until day 159's night; calling it records the same
result an on-time First does, which is what Hob's visit on day 163 waits on. The lapse still stands. Each test walks the
real lapse from Wat's offer on day 150."""
import random
from dataclasses import replace

from gotobeds_app.api.views.bottle import call_work_view
from gotobeds_app.content import check_content
from gotobeds_app.api.views.end_slot import end_slot_view
from gotobeds_app.engine import (
    SLOT_HOURS, CallBack, Choose, EndSlot, Next, Slot, State, apply, call_work, counter, holds, new_game, preview_end_slot,
    stay_ring, when_of,
)
from gotobeds_app.engine.passing.reach import possible
from gotobeds_app.engine.endings.reached import Reached
from gotobeds_app.services import shipped
from gotobeds_app.sim.players import diligent_player

LIB = shipped()
WORLD = LIB.world()
BAND = ("water", "honey")


def offered() -> State:
    state = replace(State(seed=1, day=149, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], turn=0), trust=(("wat", 3),))
    return apply(state, Choose("wat_teaches_calling", "wat_teaches"), WORLD)


def walk(state: State, until: int) -> State:
    while state.day < until:
        state = apply(state, Next() if counter(state, WORLD) else EndSlot(), WORLD)
    return state


def lapsed() -> State:
    """The commission lapsed on day 153's night; the next played day is 156, and the stay is on its night."""
    return at_night(walk(offered(), 156), 156)


def at_night(state: State, day: int) -> State:
    return replace(state, day=day, slot=Slot.NIGHT, hours_left=SLOT_HOURS[Slot.NIGHT], beat=0)


def test_the_lapsed_first_is_listed_with_no_due_day_and_the_lapse_stands() -> None:
    state = lapsed()
    assert state.ledger == () and dict(state.results)["wat_teaches_calling"] == "none"
    [work] = call_work(state, WORLD)
    assert (work.visit, work.calling, work.due, work.refused) == ("wat_teaches_calling", "wat_browband", None, None)


def test_calling_it_late_records_the_on_time_result_hangs_the_ring_and_moves_no_trust() -> None:
    state = lapsed()
    after = apply(state, CallBack("wat_teaches_calling", BAND), WORLD)
    assert dict(after.results)["wat_teaches_calling"] == "browband_called" and call_work(after, WORLD) == ()
    [band] = [h for h in after.wall if h.ring == "browband"]
    assert band.due is None and band.called == ("wat_browband", 156) and (156, "calling_back") in after.workings
    assert after.trust == state.trust and after.ledger == ()


def test_the_dog_comes_to_a_player_who_called_late_and_not_to_one_who_never_did() -> None:
    called = apply(lapsed(), CallBack("wat_teaches_calling", BAND), WORLD)
    hob = when_of(WORLD, "hob_moss")
    assert not holds(lapsed(), WORLD, hob) and holds(called, WORLD, hob)
    assert counter(replace(called, day=163, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], beat=0), WORLD) == "hob_moss"


def test_the_working_goes_after_day_159_and_is_refused_off_the_night() -> None:
    state = lapsed()
    assert [w.refused for w in call_work(at_night(state, 159), WORLD)] == [None]
    assert call_work(at_night(state, 160), WORLD) == ()
    assert [w.refused for w in call_work(replace(state, slot=Slot.MORNING), WORLD)] == ["not_night"]


def test_a_visit_never_owed_or_let_go_has_nothing_to_call() -> None:
    for results in ((), (("wat_teaches_calling", "left"),), (("wat_teaches_calling", "declined"),)):
        assert call_work(replace(at_night(new_game(1, WORLD), 155), results=results), WORLD) == ()


def test_the_night_skips_to_the_next_played_day_while_the_working_stays() -> None:
    assert lapsed().day == 156 and counter(lapsed(), WORLD) is None
    after = apply(at_night(lapsed(), 159), EndSlot(), WORLD)
    assert after.day > 160


def test_the_dog_stays_reachable_while_it_can_be_called_and_not_after() -> None:
    state = lapsed()
    hob = when_of(WORLD, "hob_moss")
    assert possible(state, WORLD, hob) and possible(at_night(state, 159), WORLD, hob)
    assert not possible(at_night(state, 160), WORLD, hob)


def test_a_diligent_player_whose_first_lapsed_calls_it() -> None:
    command = diligent_player(at_night(lapsed(), 156), LIB, WORLD, random.Random(1))
    assert isinstance(command, CallBack) and command.visit == "wat_teaches_calling"


def test_the_view_names_the_patron_and_no_due_day_for_the_lapsed_first() -> None:
    [view] = call_work_view(lapsed(), WORLD)
    assert (view.villager.id, view.due) == ("wat", None)
    assert view.stays_until is not None and view.stays_until.day == 159
    assert view.stays_until.weekday == "friday"  # Wat's offer is on day 149, Tue 30 Jun (docs/year.md)
    [owed] = call_work_view(offered(), WORLD)
    assert owed.villager.id == "wat" and owed.due is not None and owed.stays_until is None


def test_once_an_ending_is_fixed_the_lapsed_first_is_not_listed_and_holds_no_night() -> None:
    ended = replace(at_night(lapsed(), 156), ending=Reached("the_shop", "shop", "few"))
    assert call_work(ended, WORLD) == () and call_work_view(ended, WORLD) == []
    assert apply(ended, EndSlot(), WORLD).day > 157
    assert not possible(ended, WORLD, when_of(WORLD, "hob_moss")), "the dog stays out of reach once nothing can be called"


def test_the_night_the_commission_falls_due_the_sheet_shows_the_stay_not_a_lapse_of_the_band() -> None:
    state = at_night(walk(offered(), 152), 152)
    assert [o.visit for o in state.ledger] == ["wat_teaches_calling"]
    preview = preview_end_slot(state, WORLD)
    assert [(d.kind, d.ref) for d in preview.lapses] == [("commission", "wat_teaches_calling")], "the commission still lapses"
    assert [(s.day, s.ref, s.gone) for s in preview.stays] == [(159, "wat_teaches_calling", False)]
    assert stay_ring(WORLD, "wat_teaches_calling", 159) == "browband"


def test_the_night_the_band_goes_the_sheet_lists_it_and_the_state_records_no_new_result() -> None:
    state = at_night(lapsed(), 159)
    preview = preview_end_slot(state, WORLD)
    assert preview.lapses == () and [(s.day, s.ref, s.gone) for s in preview.stays] == [(159, "wat_teaches_calling", True)]
    assert apply(state, EndSlot(), WORLD).results == state.results


def test_the_view_names_the_stay_and_its_last_night_and_the_loss_the_night_it_goes() -> None:
    on = end_slot_view(at_night(walk(offered(), 152), 152), WORLD)
    assert [(v.villager.id, v.ring, v.until.weekday) for v in on.stays] == [("wat", "The mare's browband", "friday")]
    assert on.lapses == [] and on.stays_gone == [] and on.lets_go
    off = end_slot_view(at_night(lapsed(), 159), WORLD)
    assert [(v.villager.id, v.until.weekday) for v in off.stays_gone] == [("wat", "friday")] and off.stays == [] and off.lets_go


def test_the_nights_the_band_stays_the_sheet_lists_nothing() -> None:
    for day in (155, 157):
        preview = preview_end_slot(at_night(lapsed(), day), WORLD)
        assert preview.lapses == () and preview.stays == ()


def test_the_lapsed_slip_says_what_wat_left_with_the_shop() -> None:
    [work] = [w for w in call_work_view(lapsed(), WORLD) if w.visit == "wat_teaches_calling"]
    assert (work.left_with_you, work.stays_until is not None) == ("the mare's browband", True)


def test_a_reply_that_stays_with_no_left_with_you_is_a_content_problem() -> None:
    """Planted: one of Wat's two staying replies loses its field; only that one is named."""
    visits = tuple(replace(v, on_outcome={k: replace(r, left_with_you=None) for k, r in v.on_outcome.items()})
                   if v.id == "wat_teaches_calling" else v for v in LIB.content.visits)
    problems = check_content(replace(LIB.content, visits=visits), LIB.calendar, LIB.cases)
    named = [p.where for p in problems if p.reason == "missing_field" and p.where.endswith("left_with_you")]
    at = next(i for i, v in enumerate(LIB.content.visits) if v.id == "wat_teaches_calling")
    key = next(k for k, r in LIB.content.visits[at].on_outcome.items() if r.stays_until is not None)
    assert named == [f"visits[{at}].on_outcome.{key}.left_with_you"]
