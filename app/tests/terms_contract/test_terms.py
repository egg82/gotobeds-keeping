"""Patrons pay on terms (docs/decisions/trade.md, "Patrons pay on terms"), on the shipped content: Wat's renewal of
Kit's keeping asks a rarity, a secret or nothing as it is promised; the term is paid when the threading concludes,
nothing is paid when the job lapses, and Wat's next visit answers what he paid."""
from dataclasses import replace
from functools import cache

import pytest

from gotobeds_app.services import shipped
from gotobeds_app.engine import (
    Choose, EndSlot, Next, Refused, Serve, State, Terms, Thread, World, apply, counter, from_wire, last_kind, new_game,
    tags_known, terms_offered, to_wire, When,
)
from gotobeds_app.engine.passing.beat_state import holds
from tests.guided import unheld

LIB = shipped()
WAT = "wat_kit_renewal"
RENEW = Serve(WAT, "keeping_slack", "renew")
KIT_RING = ("tooth", "bit", "feather", "grass")


@cache
def world() -> World:
    return LIB.world()


@cache
def at_wat() -> State:
    """Every earlier beat let go, until Wat is at the counter asking for the renewal."""
    state = new_game(1, world())
    while counter(state, world()) != WAT:
        state = apply(state, unheld(state, world(), EndSlot()), world())
    return state


def promised() -> State:
    return apply(at_wat(), RENEW, world())


def threaded(state: State) -> State:
    """`state` played on to the night and Kit's ring threaded."""
    while state.slot.value != "night":
        state = apply(state, EndSlot(), world())
    return apply(state, Thread(WAT, KIT_RING), world())


def test_promising_the_renewal_keeps_wat_at_the_counter_asking_his_terms() -> None:
    state = promised()
    [entry] = [o for o in state.ledger if o.visit == WAT]
    assert counter(state, world()) == WAT and entry.asking and entry.works == "kit"
    assert [(t.id, t.kind) for t in terms_offered(state, world(), entry)] == [
        ("wat_chestnuts", "rarity"), ("wat_spirits", "secret"), ("wat_nothing", "nothing")]


def test_taking_a_term_sends_him_off_and_records_it_unpaid() -> None:
    state = apply(promised(), Terms(WAT, "wat_chestnuts"), world())
    assert counter(state, world()) != WAT and state.terms == ((WAT, "wat_chestnuts"),)
    assert not any(o.asking for o in state.ledger) and state.held("horse_chestnut") == 0
    assert last_kind(state, world(), "wat") == "", "nothing is paid until the work is done"


def test_a_rarity_goes_into_stock_when_the_ring_is_tied() -> None:
    done = threaded(apply(promised(), Terms(WAT, "wat_chestnuts"), world()))
    assert dict(done.results)[WAT] != "none" and done.held("horse_chestnut") == 2
    assert last_kind(done, world(), "wat") == "rarity"


def test_a_when_naming_a_job_reads_that_job_and_not_the_patrons_last() -> None:
    done = threaded(apply(promised(), Terms(WAT, "wat_chestnuts"), world()))
    on = [When(None, ("rarity",), terms="wat", job=job) for job in (WAT, "wat_sedge_rings")]
    assert [holds(done, world(), w) for w in on] == [True, False]
    assert not holds(apply(promised(), Terms(WAT, "wat_chestnuts"), world()), world(), on[0]), "paid only once done"


def test_a_secret_writes_its_page_and_teaches_the_ingredients_tags() -> None:
    before = apply(promised(), Terms(WAT, "wat_spirits"), world())
    spirits = next(x for x in world().content.ingredients if x.id == "spirits")
    assert not tags_known(before, world(), spirits)
    done = threaded(before)
    assert "spirits_wat" in dict(done.learned) and tags_known(done, world(), spirits)
    assert last_kind(done, world(), "wat") == "secret"


def test_a_written_secret_is_not_offered_again() -> None:
    done = threaded(apply(promised(), Terms(WAT, "wat_spirits"), world()))
    entry = replace(next(o for o in promised().ledger if o.visit == WAT), visit="wat_sedge_rings", outcome="ferry_release")
    assert [t.id for t in terms_offered(done, world(), entry)] == ["wat_chestnuts", "wat_nothing"]


def test_letting_him_go_asks_nothing_and_so_does_ending_the_slot() -> None:
    for command in (Next(), EndSlot()):
        state = apply(promised(), command, world())
        assert state.terms == ((WAT, "wat_nothing"),) and not any(o.asking for o in state.ledger)
        assert any(o.visit == WAT and o.works == "kit" for o in state.ledger), "the work is still owed"


def test_a_lapsed_job_pays_nothing() -> None:
    state = apply(promised(), Terms(WAT, "wat_chestnuts"), world())
    due = next(o.due for o in state.ledger if o.visit == WAT)
    while state.day <= due:
        state = apply(state, EndSlot(), world())
    assert dict(state.results)[WAT] == "none" and state.held("horse_chestnut") == 0
    assert last_kind(state, world(), "wat") == ""


@pytest.mark.parametrize(("command", "code"), [
    (Terms(WAT, "wat_chestnuts"), "not_asking"),
    (Terms("bryony_gran_tired", "wat_chestnuts"), "not_asking"),
])
def test_terms_with_nothing_being_asked_are_refused(command: Terms, code: str) -> None:
    with pytest.raises(Refused) as e:
        apply(at_wat(), command, world())
    assert e.value.reason == code


def test_a_term_not_offered_is_refused_and_a_promise_is_not_served_twice() -> None:
    for command, code in ((Terms(WAT, "bryony_sundew"), "unknown_term"), (RENEW, "already_owed")):
        with pytest.raises(Refused) as e:
            apply(promised(), command, world())
        assert e.value.reason == code


def test_an_ask_pick_already_taken_is_refused() -> None:
    state = new_game(1, world())
    while counter(state, world()) != "bryony_keep_gran":
        state = apply(state, unheld(state, world(), EndSlot()), world())
    chosen = apply(state, Choose("bryony_keep_gran", "bryony_asked"), world())
    assert counter(chosen, world()) == "bryony_keep_gran"
    with pytest.raises(Refused) as e:
        apply(chosen, Choose("bryony_keep_gran", "you_asked"), world())
    assert e.value.reason == "already_owed"


def test_the_terms_command_round_trips_on_the_wire() -> None:
    assert to_wire(Terms(WAT, "wat_nothing")) == ("terms", {"visit": WAT, "term": "wat_nothing"})
    assert from_wire("terms", {"visit": WAT, "term": "wat_nothing"}) == Terms(WAT, "wat_nothing")
    with pytest.raises(Refused):
        from_wire("terms", {"visit": WAT})
