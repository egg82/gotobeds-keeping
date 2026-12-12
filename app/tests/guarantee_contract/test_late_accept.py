"""A commission taken late on its due day (docs/decisions/counter.md, "Making at the counter turns stock into a remedy; a
kept thing doesn't change", `no_counter_time`): the remedy Abner's dropsy visit owes needs the herb bed's afternoon work
and then its own making, two hours each, and day 187's afternoon is the only slot left before the 188-190 skip. The shop
takes it only when the open counter hours fit that cheapest finish (#939)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, EndSlot, Refused, Serve, Slot, State, World, apply, new_game
from gotobeds_app.sim.guarantee import check_accepted
from tests.sim_contract.lib import library
from tests.visits_contract.build import to_counter

VISIT = "abner_maud_dropsy"
SERVE = Serve(VISIT, "maud_dropsy", "angelica_maud")
AFTERNOON = SLOT_HOURS[Slot.AFTERNOON]


def _left_on_the_ledger_at(slot: Slot, hours: int) -> tuple[State, World]:
    """The visit passed over on day 184 (it sits on the ledger, not promised), then day 187's `slot` with `hours` left."""
    w = library().world()
    start = replace(new_game(92, w), day=184, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], stock=(),
                    results=(("abner_maud_years", "maud_grey_hair"),))
    left = apply(to_counter(start, w, VISIT), EndSlot(), w)
    return replace(left, day=187, slot=slot, hours_left=hours), w


def _refusal(before: State, w: World) -> str | None:
    try:
        apply(before, SERVE, w)
    except Refused as raised:
        return raised.reason
    return None


@pytest.mark.parametrize(("slot", "hours"), [(Slot.AFTERNOON, AFTERNOON), (Slot.MORNING, 2), (Slot.MORNING, 0)])
def test_the_commission_taken_with_hours_enough_is_accepted_and_can_be_finished(slot: Slot, hours: int) -> None:
    """The whole afternoon (exactly four hours); the morning's last two hours (the herb bed) with the afternoon's make;
    the morning gone and the afternoon whole."""
    before, w = _left_on_the_ledger_at(slot, hours)
    after = apply(before, SERVE, w)
    assert [o.visit for o in after.ledger if o.promised] == [VISIT]
    assert check_accepted(before, after, library(), w) == []


@pytest.mark.parametrize("hours", [AFTERNOON - 1, AFTERNOON - 2, 0])
def test_the_commission_taken_with_too_few_hours_is_refused_no_counter_time(hours: int) -> None:
    """One hour short of the four the herb bed and the make need, on the last afternoon before the skip: refused."""
    before, w = _left_on_the_ledger_at(Slot.AFTERNOON, hours)
    assert _refusal(before, w) == "no_counter_time"
