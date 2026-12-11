"""A lapsed stay holds no days, and any open commission can be let go now (#832; docs/decisions/days.md, "Every played day is
worth playing"). `LetItGo` settles a commission as its lapse would, and ends the stay of one whose reply has a `stays_until`."""
import pytest
from dataclasses import replace

from gotobeds_app import engine
from gotobeds_app.engine import SLOT_HOURS, EndSlot, Open, Refused, Slot, State, apply, call_work, new_game, preview_end_slot
from gotobeds_app.api.views.wall.let_go import let_go_view
from gotobeds_app.engine.counter.visits import expire
from gotobeds_app.engine.commands.wire import from_wire, to_wire
from tests.back_room_contract.test_browband_stays import WORLD, at_night, lapsed, offered, walk

KEEPING = Open("bryony_gran_tired", 100, owes="sleep_tea", outcome="bryony_sleep_tea")


def lapse_night() -> State:
    return at_night(walk(offered(), 153), 153)


def test_a_night_ends_with_a_skip_while_the_stay_is_callable() -> None:
    after = apply(lapse_night(), EndSlot(), WORLD)
    assert after.day == 158 and after.ledger == ()
    assert [w.refused for w in call_work(at_night(after, 158), WORLD)] == [None], "still callable on the next played night"


def test_the_sheet_on_the_lapse_night_shows_the_skip_and_the_stay_still_callable() -> None:
    preview = preview_end_slot(lapse_night(), WORLD)
    assert preview.arrives.day == 158 and [d.day for d in preview.skipped] == [154, 155, 156, 157]
    assert [(s.day, s.ref, s.gone) for s in preview.stays] == [(159, "wat_teaches_calling", False)]


def test_a_skip_past_the_last_night_lists_the_object_as_gone() -> None:
    state = replace(at_night(walk(offered(), 158), 158), day=158)
    after = preview_end_slot(state, WORLD)
    assert after.arrives.day == 162
    assert [(s.day, s.ref, s.gone) for s in after.stays] == [(159, "wat_teaches_calling", True)]


def test_letting_an_owed_calling_go_lapses_it_now_and_ends_its_stay() -> None:
    owed = offered()
    lapsed = expire(replace(owed, day=owed.day + 5), WORLD)
    after = apply(owed, engine.LetItGo("wat_teaches_calling"), WORLD)
    assert after.ledger == () and after.trust == lapsed.trust
    assert dict(after.results)["wat_teaches_calling"] == "none"
    assert call_work(at_night(after, 152), WORLD) == (), "the object goes back with the lapse"


def test_letting_a_lapsed_stay_go_ends_it_and_costs_nothing_more() -> None:
    state = walk(offered(), 154)
    after = apply(state, engine.LetItGo("wat_teaches_calling"), WORLD)
    assert after.trust == state.trust and call_work(at_night(after, 158), WORLD) == ()
    assert apply(at_night(after, 153), EndSlot(), WORLD).day >= 158


def test_letting_owed_work_go_settles_it_as_its_lapse_would() -> None:
    state = replace(new_game(1, WORLD), ledger=(KEEPING,), day=95, slot=Slot.AFTERNOON, hours_left=SLOT_HOURS[Slot.AFTERNOON])
    lapsed = expire(replace(state, day=KEEPING.due + 1), WORLD)
    after = apply(state, engine.LetItGo(KEEPING.visit), WORLD)
    assert (after.ledger, after.results, after.trust) == (lapsed.ledger, lapsed.results, lapsed.trust)
    assert dict(after.trust) != dict(state.trust), "a promise broken moves trust"


def test_it_is_refused_for_what_is_not_open_and_for_a_remedy_set_aside() -> None:
    state = replace(new_game(1, WORLD), ledger=(replace(KEEPING, set_aside=True),))
    for visit in ("bryony_gran_tired", "nobody"):
        with pytest.raises(Refused):
            apply(replace(new_game(1, WORLD) if visit == "nobody" else state), engine.LetItGo(visit), WORLD)


def test_the_wire_form_round_trips() -> None:
    assert to_wire(engine.LetItGo("x")) == ("let_it_go", {"visit": "x"}) and from_wire("let_it_go", {"visit": "x"}) == engine.LetItGo("x")


def test_the_page_is_offered_let_it_go_for_promised_work_and_a_stay_but_not_the_guided_first() -> None:
    owed = let_go_view(offered(), WORLD, "wat_teaches_calling", promised_only=True)
    assert owed is not None and owed.promise_broken and owed.ring == "The mare's browband"
    stay = let_go_view(lapsed(), WORLD, "wat_teaches_calling", promised_only=False)
    assert stay is not None and not stay.promise_broken and stay.ring == "The mare's browband"
    assert owed.no_second_chance is not None and owed.no_second_chance.id == "wat", "his second offer follows only an unmet or left First"
    kit = Open("wat_kit_grow", 100, outcome="wat_release_kit", releases="kit_whole")
    keeping = let_go_view(replace(new_game(1, WORLD), ledger=(kit,), day=95, slot=Slot.AFTERNOON), WORLD, kit.visit, promised_only=True)
    assert keeping is not None and keeping.promise_broken and keeping.no_second_chance is None, "a diagnosis is offered again after a miss"
    first = replace(new_game(1, WORLD), ledger=(Open("bryony_gran_tired", 12, owes="sleep_tea", outcome="bryony_sleep_tea"),))
    assert let_go_view(first, WORLD, "bryony_gran_tired", promised_only=True) is None, "days 1-2 offer only the guided action"


def test_a_visit_placed_twice_and_let_go_once_still_reads_as_let_go() -> None:
    state = lapsed()
    twice = replace(state, results=(*state.results, ("wat_teaches_calling", "none")))
    assert call_work(twice, WORLD) != (), "two lapses are not a let go: the stay is still callable"
    gone = apply(twice, engine.LetItGo("wat_teaches_calling"), WORLD)
    assert call_work(gone, WORLD) == ()
