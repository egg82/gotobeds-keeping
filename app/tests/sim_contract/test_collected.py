"""The call-back check follows the rule the engine keeps (docs/decisions/counter.md, "A promised remedy is set aside, and
collected"): the villager calls back in the next front-room slot the shopkeeper is awake for, so a night that makes the
morning slept through moves the call-back to the afternoon, and the check moves with it."""
from dataclasses import replace

from gotobeds_app.engine import Open, Slot, State, calls_back, new_game
from gotobeds_app.sim.collected import Collected
from tests.sim_contract.lib import library

VISIT = "josiah_fog_cough"


def _setup() -> tuple[State, State, State, Collected]:
    """Set aside on day 32 afternoon with day 33's morning awake, then the night makes it slept through."""
    w = library().world()
    base = new_game(1, w)
    returns = w.content.visit_by_id[VISIT].returns
    aside = replace(base, day=32, slot=Slot.AFTERNOON, ledger=(Open(VISIT, 40, owes="x", set_aside=True),))
    slept = replace(aside, slot=Slot.NIGHT, slept=(33,))
    woken = replace(slept, day=33, slot=Slot.AFTERNOON, next_up=(returns,))
    return aside, slept, woken, Collected()


def test_a_morning_slept_through_moves_the_call_back_to_the_afternoon_without_a_violation() -> None:
    w = library().world()
    aside, slept, woken, collected = _setup()
    assert calls_back(woken, w, VISIT) == (33, Slot.AFTERNOON)
    assert collected.record(replace(aside, ledger=()), aside, w) == []
    assert collected.record(aside, slept, w) == []
    assert collected.record(slept, woken, w) == []


def test_the_return_not_brought_in_the_awake_slot_still_goes_red() -> None:
    w = library().world()
    aside, slept, woken, collected = _setup()
    collected.record(replace(aside, ledger=()), aside, w)
    collected.record(aside, slept, w)
    missed = replace(woken, next_up=())
    assert collected.record(slept, missed, w) == []
    found = collected.record(missed, replace(missed, slot=Slot.NIGHT), w)
    assert [v.invariant for v in found] == ["not_collected"]
