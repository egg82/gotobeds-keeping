"""The finish check places each sourcing where the engine lets it happen (`engine/supply/comes.py`, `Source`): the herb bed
and the cart in an afternoon, a cart lot on a cart day, and a sourcing paid in kind with what the shop holds then. The real
world, with afternoons shut by an added calendar event where a case needs it."""
from dataclasses import replace

import pytest

from gotobeds_app.engine import SLOT_HOURS, Slot, State, World, new_game
from gotobeds_app.engine.supply.finish import finish_refusal
from tests.calendar_contract.build import cal, event
from tests.sim_contract.lib import library

ANGELICA = "angelica_draught"
GINGER = "warm_ginger"
CART_DAYS = (5, 12)


def _world(shut: tuple[int, ...] = ()) -> World:
    w = library().world()
    if not shut:
        return w
    when = {"dates": [w.calendar.date_of(d).isoformat() for d in shut]}
    shutting = cal(events=[event("shut", when, closes=["afternoon"])]).events
    return replace(w, calendar=replace(w.calendar, events=(*w.calendar.events, *shutting)))


def _morning(day: int, w: World, **held: int) -> State:
    return replace(new_game(1, w), day=day, slot=Slot.MORNING, hours_left=SLOT_HOURS[Slot.MORNING], stock=tuple(held.items()))


def test_an_afternoon_only_sourcing_with_only_mornings_left_is_refused() -> None:
    open_ = _world()
    assert finish_refusal(_morning(10, open_), open_, 10, ANGELICA) is None
    shut = _world((10,))
    assert finish_refusal(_morning(10, shut), shut, 10, ANGELICA) == "no_counter_time"


def test_a_cart_sourcing_with_no_cart_day_before_due_is_refused_and_with_one_accepted() -> None:
    w = _world()
    assert finish_refusal(_morning(6, w, sage=1), w, CART_DAYS[1] - 1, GINGER) == "no_counter_time"
    assert finish_refusal(_morning(6, w, sage=1), w, CART_DAYS[1], GINGER) is None


def test_a_sourcing_paid_in_kind_with_what_the_shop_lacks_is_refused_unless_it_can_be_had_first() -> None:
    w = _world()
    cart_afternoon = replace(_morning(CART_DAYS[1], w), slot=Slot.AFTERNOON, hours_left=2)
    assert finish_refusal(cart_afternoon, w, CART_DAYS[1], GINGER) == "no_counter_time"
    assert finish_refusal(replace(cart_afternoon, stock=(("sage", 1),)), w, CART_DAYS[1], GINGER) is None
    assert finish_refusal(_morning(6, w), w, CART_DAYS[1], GINGER) is None


@pytest.mark.parametrize("remedy", [ANGELICA, GINGER])
def test_a_remedy_already_in_hand_to_make_needs_only_the_make(remedy: str) -> None:
    w = _world((10,))
    inputs = {"angelica_draught": "angelica", "warm_ginger": "ginger"}[remedy]
    assert finish_refusal(_morning(10, w, **{inputs: 1}), w, 10, remedy) is None


def test_a_remedy_only_a_route_can_supply_is_finished_on_a_walking_day_and_not_before_or_once_her_walks_stop() -> None:
    w = _world()
    tea = next(r for r in w.content.recipes if r.makes == ANGELICA)
    recipes = tuple(replace(r, inputs=(("sundew", 1),)) if r is tea else r for r in w.content.recipes)
    sourcing = tuple(s for s in w.content.sourcing if s.id != "bryony_sundew")
    sundew = replace(w, content=replace(w.content, recipes=recipes, sourcing=sourcing))
    state = _morning(112, sundew)
    assert finish_refusal(state, sundew, 116, ANGELICA) == "no_counter_time"
    assert finish_refusal(state, sundew, 124, ANGELICA) is None
    assert finish_refusal(replace(state, asked=(("ring", "bryony"),)), sundew, 124, ANGELICA) == "no_counter_time"
    wider = tuple(replace(s, brings=(*s.brings, ("comfrey", 1))) if s.id == "route_lode" else s for s in sundew.content.sourcing)
    both = replace(sundew, content=replace(sundew.content, sourcing=wider))
    assert finish_refusal(state, both, 116, ANGELICA) == "no_counter_time"  # the route comes for comfrey, not the sundew it is out of season for
    assert finish_refusal(state, both, 124, ANGELICA) is None
