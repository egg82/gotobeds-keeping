"""A wait for the carter lands where the cart can be used (docs/decisions/trade.md, "Sourcing is an afternoon's
commitment, paid in hours and in kind"): committed from a day-25 morning with nothing in stock that the cart takes, a wait
landed where the cart's afternoon passed unseen."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import (
    EndSlot, Refused, Slot, State, WaitFor, World, apply, preview_wait, slot_done, sourceable,
)
from gotobeds_app.engine.slots import enter
from gotobeds_app.engine.stock import put
from gotobeds_app.sim.landing import check_wait_usable
from gotobeds_app.sim.run import play, steps
from tests.sim_contract.lib import library

DAY = 25
SEED = 7


def _day_25_mornings() -> list[tuple[str, State, World]]:
    world = library().world()
    found: list[tuple[str, State, World]] = []
    for player in ("diligent", "obliging"):
        run = play(library(), SEED, player, DAY + 4, checked=False)
        found += [(player, _bare(before, world), world) for before, _ in steps(run, world)
                  if before.day == DAY and before.slot is Slot.MORNING and slot_done(before, world)]
    return found


def _no_call_back_morning() -> tuple[State, World]:
    return next((before, world) for _, before, world in _day_25_mornings() if not any(o.set_aside for o in before.ledger))


def _bare(state: State, world: World) -> State:
    """`state` without the herbs and remedies the carter takes: a week's bed leaves spares the run's player keeps."""
    takes = {w for s in world.content.sourcing if s.supply.kind == "event" and s.supply.ref == "carter" for w in s.wants}
    return replace(state, stock=tuple((x, n) for x, n in state.stock if x not in takes))


def _cart_takes(state: State, world: World) -> bool:
    return any(state.held(w) for s in world.content.sourcing if s.supply.kind == "event" and s.supply.ref == "carter" for w in s.wants)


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


def test_a_committed_carter_wait_reaches_an_afternoon_where_the_cart_can_be_used() -> None:
    mornings = _day_25_mornings()
    assert {p for p, _, _ in mornings} == {"diligent", "obliging"}
    assert all(_reaches_a_carter_afternoon(before, world) for _, before, world in mornings)


def test_the_wait_is_refused_when_the_shop_holds_nothing_the_cart_takes() -> None:
    """A call-back due first (a set-aside held) is refused `played_day_between`; the rest `no_sourcing_on_arrival`."""
    refused_with: dict[bool, set[str]] = {True: set(), False: set()}
    for _, before, world in _day_25_mornings():
        assert not _cart_takes(before, world)
        with pytest.raises(Refused) as refused:
            preview_wait(before, world, "carter")
        refused_with[any(o.set_aside for o in before.ledger)].add(refused.value.reason)
    assert refused_with == {True: {"played_day_between"}, False: {"no_sourcing_on_arrival"}}


def test_the_wait_is_offered_once_the_shop_holds_a_bottled_remedy() -> None:
    before, world = _no_call_back_morning()
    stocked = put(before, (("bottled_stock", 1),))
    assert preview_wait(stocked, world, "carter").arrives.day == DAY + 1
    assert _reaches_a_carter_afternoon(stocked, world)
    assert check_wait_usable(apply(stocked, WaitFor("carter"), world), "carter", world) == []


def test_the_sim_check_goes_red_on_a_landing_with_nothing_the_cart_takes() -> None:
    before, world = _no_call_back_morning()
    unplayed = next(d for d in range(DAY + 1, DAY + 8) if d not in {p.day for p in library().content.days.played})
    landed = enter(before, world, unplayed, Slot.MORNING)
    assert [v.invariant for v in check_wait_usable(landed, "carter", world)] == ["wait_unusable"]
    assert check_wait_usable(landed, "lady_day", world) == []
