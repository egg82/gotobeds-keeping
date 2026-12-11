"""A wait for the carter lands where the cart can be used (docs/decisions/trade.md, "Sourcing is an afternoon's
commitment, paid in hours and in kind"): committed from the day-22 morning of the sim's first seed, with nothing in stock
that the cart takes, it landed on a Tuesday whose afternoon passed unseen."""
import pytest

from gotobeds_app.engine import EndSlot, Refused, Slot, State, WaitFor, World, apply, slot_done, sourceable
from gotobeds_app.sim.run import play, steps
from tests.sim_contract.lib import library

DAY = 22


def _day_22_mornings() -> list[tuple[str, State, World]]:
    world = library().world()
    found = []
    for player in ("diligent", "obliging"):
        run = play(library(), 1, player, DAY + 4, checked=False)
        found += [(player, before, world) for before, _ in steps(run, world)
                  if before.day == DAY and before.slot is Slot.MORNING and slot_done(before, world)]
    return found


def _reaches_a_carter_afternoon(before: State, world: World) -> bool:
    """The wait is refused, or ending slots from where it lands reaches an afternoon where a carter sourcing is accepted."""
    try:
        state = apply(before, WaitFor("carter"), world)
    except Refused:
        return True
    arrival = state.day
    for _ in range(4):
        if state.day == arrival and state.slot is Slot.AFTERNOON and any(
                s.supply.kind == "event" and s.supply.ref == "carter" for s in sourceable(state, world)):
            return True
        state = apply(state, EndSlot(), world)
    return False


@pytest.mark.xfail(strict=True, reason="#833: preview_wait checks only that the arrival morning is not empty")
def test_a_committed_carter_wait_reaches_an_afternoon_where_the_cart_can_be_used() -> None:
    mornings = _day_22_mornings()
    assert {p for p, _, _ in mornings} == {"diligent", "obliging"}
    assert all(_reaches_a_carter_afternoon(before, world) for _, before, world in mornings)
