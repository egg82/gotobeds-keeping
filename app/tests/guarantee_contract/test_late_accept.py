"""A commission taken late on its due day (docs/decisions/days.md, "A deadline must leave at least one open slot"): the
remedy Abner's dropsy visit owes needs the herb bed's afternoon work and then its own making, four hours, and day 187's
afternoon is the only slot left before the 188-190 skip. Taken with the afternoon whole the fork finishes it; taken with
two hours spent, no path does (#939)."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, EndSlot, Serve, Slot, State, apply, new_game
from gotobeds_app.sim.guarantee import check_accepted
from tests.sim_contract.lib import library
from tests.visits_contract.build import to_counter

VISIT = "abner_maud_dropsy"


def _left_on_the_ledger_at(hours: int) -> tuple[State, State]:
    """The visit passed over on day 184 (it sits on the ledger, not promised), then served on day 187's afternoon with
    `hours` of it left."""
    w = library().world()
    start = replace(new_game(92, w), day=184, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], stock=(),
                    results=(("abner_maud_years", "maud_grey_hair"),))
    left = apply(to_counter(start, w, VISIT), EndSlot(), w)
    before = replace(left, day=187, slot=Slot.AFTERNOON, hours_left=hours)
    return before, apply(before, Serve(VISIT, "maud_dropsy", "angelica_maud"), w)


def test_the_commission_taken_with_the_afternoon_whole_can_be_finished() -> None:
    before, after = _left_on_the_ledger_at(SLOT_HOURS[Slot.AFTERNOON])
    assert [o.visit for o in after.ledger if o.promised] == [VISIT], "the serve promised it"
    assert check_accepted(before, after, library(), library().world()) == []


@pytest.mark.xfail(strict=True, reason="#939: taken with two afternoon hours left, no path makes the draught by day 187")
def test_the_commission_taken_with_two_hours_spent_can_be_finished() -> None:
    before, after = _left_on_the_ledger_at(SLOT_HOURS[Slot.AFTERNOON] - 2)
    assert check_accepted(before, after, library(), library().world()) == []
