"""The finish check places each sourcing where the engine lets it happen (`engine/supply/comes.py`, `Source`): the herb bed
and the cart in an afternoon, a cart lot on a cart day, and a sourcing paid in kind with what the shop holds then. The real
world, with afternoons shut by an added calendar event where a case needs it."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, Slot, State, World, new_game
from gotobeds_app.engine.supply.comes import comes_in
from gotobeds_app.engine.supply.finish import finish_refusal
from tests.calendar_contract.build import cal, event
from tests.sim_contract.lib import library

FOG = "fog_syrup"
FOG_DAY = 31
"""A day the fog syrup is known on (from day 30): every input it takes comes only from the herb bed."""
GINGER = "warm_ginger"
CART_DAYS = (5, 12)


def shut_world(shut: tuple[int, ...] = ()) -> World:
    w = library().world()
    if not shut:
        return w
    when = {"dates": [w.calendar.date_of(d).isoformat() for d in shut]}
    shutting = cal(events=[event("shut", when, closes=["afternoon"])]).events
    return replace(w, calendar=replace(w.calendar, events=(*w.calendar.events, *shutting)))


def morning_on(day: int, w: World, **held: int) -> State:
    return replace(new_game(1, w), day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], stock=tuple(held.items()))


def test_the_fog_syrups_inputs_are_sourced_only_in_the_afternoon() -> None:
    w = shut_world()
    inputs = {x for r in w.content.recipes if r.id == FOG for x, _ in r.inputs}
    sourcings = [s for s in w.content.sourcing if inputs & {x for x, _ in s.brings}]
    assert inputs and sourcings
    assert not any(comes_in(w, s, FOG_DAY, Slot.MORNING) for s in sourcings)
    assert all(comes_in(w, s, FOG_DAY, Slot.AFTERNOON) for s in sourcings)


def test_an_afternoon_only_sourcing_with_only_mornings_left_is_refused() -> None:
    open_ = shut_world()
    assert finish_refusal(morning_on(FOG_DAY, open_), open_, FOG_DAY, FOG) is None
    shut = shut_world((FOG_DAY,))
    assert finish_refusal(morning_on(FOG_DAY, shut), shut, FOG_DAY, FOG) == "no_counter_time"


def test_a_cart_sourcing_with_no_cart_day_before_due_is_refused_and_with_one_accepted() -> None:
    w = shut_world()
    assert finish_refusal(morning_on(6, w, sage=1), w, CART_DAYS[1] - 1, GINGER) == "no_counter_time"
    assert finish_refusal(morning_on(6, w, sage=1), w, CART_DAYS[1], GINGER) is None


def test_a_sourcing_paid_in_kind_with_what_the_shop_lacks_is_refused_unless_it_can_be_had_first() -> None:
    w = shut_world()
    cart_afternoon = replace(morning_on(CART_DAYS[1], w), slot=Slot.AFTERNOON, hours_left=2)
    assert finish_refusal(cart_afternoon, w, CART_DAYS[1], GINGER) == "no_counter_time"
    assert finish_refusal(replace(cart_afternoon, stock=(("sage", 1),)), w, CART_DAYS[1], GINGER) is None
    assert finish_refusal(morning_on(6, w), w, CART_DAYS[1], GINGER) is None


@pytest.mark.parametrize("remedy", [FOG, GINGER])
def test_a_remedy_already_in_hand_to_make_needs_only_the_make(remedy: str) -> None:
    w = shut_world((FOG_DAY,))
    held = {FOG: {"angelica": 1, "comfrey": 1}, GINGER: {"ginger": 1}}[remedy]
    assert finish_refusal(morning_on(FOG_DAY, w, **held), w, FOG_DAY, remedy) is None
