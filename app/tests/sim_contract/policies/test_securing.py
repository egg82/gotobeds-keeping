"""Securing the path for every promise (`players/securing.py`): the careful policy buys from the cart as the seeded players
do, and before a promise's due day pays for the way its remedy's missing input arrives: the cart lot bringing it when it
can pay, the herb bed for the lot's price when it holds none, on the cart's afternoon or one before it. Being harmless,
it never promises night work: it declines a night-work ask at the counter (`branches/routes.py`). It does not promise
what no way reaches once the promises ahead have theirs, though the engine, reading the promise alone, would take it."""

import random

from gotobeds_app.engine import (
    Choose, Make, Open, Serve, Slot, Source, State, apply, cart_days, counter, lots_on, offers, recipe_for,
)
from gotobeds_app.engine.state import replace as state_with
from gotobeds_app.engine.supply.finish import finish_refusal
from gotobeds_app.sim import play
from gotobeds_app.sim.players.declining import Declined, PassedBy, Why, promised_kind
from gotobeds_app.sim.players.securing import withheld, path_step, wayless
from gotobeds_app.sim.policies import load_policies, variants
from gotobeds_app.sim.policies.runs import policy_player
from gotobeds_app.sim.run import steps
from tests.sim_contract.lib import library

LIB = library()
WORLD = LIB.world()
CUSTOMERS = WORLD.content.customers.visits if WORLD.content.customers is not None else frozenset[str]()
POOL = sorted(CUSTOMERS)[0]
POLICIES = {p.name: p for p in load_policies()}
STEPS = [b for b, a in steps(play(LIB, 1, "diligent", 40, checked=False), WORLD) if a is not None]
AFTERNOONS = [b for b in STEPS if b.slot is Slot.AFTERNOON and b.hours_left >= 4]
CART = next(b for b in AFTERNOONS if any(o.sourcing.wants and o.sourcing.supply.kind == "event" for o in offers(b, WORLD)))
LOT = next(o.sourcing for o in offers(CART, WORLD) if o.sourcing.wants and o.sourcing.supply.kind == "event")
GOOD = LOT.brings[0][0]
REMEDY = next(r.makes for r in WORLD.content.recipes if r.inputs == ((GOOD, 1),))
BEFORE = next(b for b in reversed(AFTERNOONS) if b.day < CART.day and not lots_on(WORLD, b.day))
FODDER = frozenset(x for s in WORLD.content.sourcing if s.supply.kind == "herb_bed" for x, _ in s.brings)


def _owing(state: State, due: int, **stock: int) -> State:
    return state_with(state, ledger=(Open(POOL, due, owes=REMEDY),), stock=tuple(sorted(stock.items())), coming=(), bought=())


def _tended(state: State) -> State:
    """`state` with this week's herb bed tended, so the careful policy's weekly tending does not come first."""
    return state_with(state, bought=(("herb_bed", state.day),))


def _careful(state: State):
    careful = POLICIES["careful"]
    return policy_player(WORLD, careful, variants(WORLD, careful)[0], 1)(state, LIB, WORLD, random.Random(1))


def test_the_careful_policy_secures_and_no_other() -> None:
    assert sorted(p.name for p in load_policies() if p.secures) == ["careful"]


def test_a_promise_whose_cart_lot_it_cannot_pay_has_the_herb_bed_tended_on_the_carts_afternoon() -> None:
    state = _owing(CART, CART.day + 2)
    assert GOOD not in dict(state.stock) and not any(state.held(w) for w in LOT.wants)
    assert finish_refusal(state, WORLD, CART.day + 2, REMEDY) is None
    assert path_step(state, WORLD) == _careful(state) == Source("herb_bed")


def test_a_promise_whose_cart_comes_later_has_the_herb_bed_tended_before_it() -> None:
    state = _owing(BEFORE, CART.day)
    assert finish_refusal(state, WORLD, CART.day, REMEDY) is None
    assert path_step(state, WORLD) == _careful(state) == Source("herb_bed")


def test_a_promise_whose_cart_lot_it_can_pay_buys_the_lot() -> None:
    pay = next(w for w in LOT.wants if w in FODDER)
    state = _tended(_owing(CART, CART.day + 2, **{pay: 1}))
    chosen = _careful(state)
    assert isinstance(chosen, Source) and chosen.sourcing in {s.id for s in WORLD.content.sourcing if (GOOD, 1) in s.brings}


def test_a_promise_with_its_input_held_takes_no_path_step() -> None:
    assert path_step(_owing(CART, CART.day + 2, **{GOOD: 1}), WORLD) is None
    assert path_step(_owing(CART, CART.day + 2, **{REMEDY: 1}), WORLD) is None


def test_an_owed_make_comes_before_buying_from_the_cart() -> None:
    pay = next(w for w in LOT.wants if w in FODDER)
    chosen = _careful(_tended(_owing(CART, CART.day, **{GOOD: 1, pay: 1})))
    assert isinstance(chosen, Make) and chosen.recipe == next(r.id for r in WORLD.content.recipes if r.makes == REMEDY)


def test_a_make_for_a_promise_due_later_waits_on_the_path_step_of_one_due_sooner() -> None:
    later = next(r for r in WORLD.content.recipes if len(r.inputs) == 1 and r.inputs[0][1] == 1 and r.makes != REMEDY
                 and r.inputs[0][0] not in (GOOD, *LOT.wants) and r.known_day <= CART.day)
    other = next(v for v in sorted(CUSTOMERS) if v != POOL)
    state = state_with(_owing(CART, CART.day + 2, **{later.inputs[0][0]: 1}),
                       ledger=(Open(POOL, CART.day + 2, owes=REMEDY), Open(other, CART.day + 5, owes=later.makes)))
    assert path_step(state, WORLD) == _careful(state) == Source("herb_bed")


def test_no_path_step_outside_the_afternoon() -> None:
    morning = next(b for b in STEPS if b.slot is Slot.MORNING and b.day >= CART.day - 3)
    assert path_step(_owing(morning, morning.day + 3), WORLD) is None


def _night_ask() -> State:
    """The first state of the diligent run with an ask at the counter all of whose picks owe a keeping, a calling back or a
    forgetting."""
    def night(beat: str | None) -> bool:
        visit = None if beat is None else WORLD.content.visit_by_id.get(beat)
        return visit is not None and visit.kind == "ask" and all(
            r.works or r.calls or r.forgets for r in visit.on_outcome.values())
    return next(b for b in STEPS if night(counter(b, WORLD)))


def test_a_night_work_ask_at_the_counter_is_declined() -> None:
    state = _night_ask()
    beat = counter(state, WORLD)
    assert beat is not None
    pick = next(iter(WORLD.content.visit_by_id[beat].on_outcome))
    after = apply(state, Choose(beat, pick), WORLD)
    assert any(o.at_night for o in after.ledger if o.visit == beat)
    assert _careful(state) == Declined(beat, Why.NIGHT_WORK, promised_kind(state, after, beat))


def _one_lot_serve() -> tuple[State, Serve, str, int]:
    """A morning with an ordinary customer at the counter, a serve of theirs that owes a remedy made from one cart good,
    the good, and the one cart day bringing it before the promise falls due."""
    days = WORLD.content.customers.promise_days if WORLD.content.customers is not None else None
    assert days is not None
    for state in (b for b in STEPS if b.slot is Slot.MORNING and counter(b, WORLD) in CUSTOMERS):
        visit = WORLD.content.visit_by_id[counter(state, WORLD) or ""]
        case = LIB.cases[visit.case or ""]
        for condition, remedies in case.treats.items():
            for r in remedies:
                reply = visit.on_outcome.get(case.remedy(r).outcome)
                recipe = None if reply is None or reply.hands_over is None else recipe_for(WORLD, reply.hands_over)
                if recipe is None or len(recipe.inputs) != 1:
                    continue
                on = cart_days(WORLD, recipe.inputs[0][0], state.day, state.day + days)
                if len(on) == 1:
                    return state, Serve(visit.id, condition, r), recipe.makes, on[0]
    raise AssertionError("no customer's remedy comes by one cart day only")


def test_a_promise_that_takes_the_way_another_promise_needs_is_not_made() -> None:
    state, serve, remedy, day = _one_lot_serve()
    other = next(v for v in sorted(CUSTOMERS) if v != serve.visit)
    alone = state_with(state, ledger=(), stock=(), coming=(), bought=())
    ahead = state_with(alone, ledger=(Open(other, day, owes=remedy),))
    assert withheld(alone, WORLD, serve) is None
    assert wayless(ahead, WORLD) == frozenset() and wayless(apply(ahead, serve, WORLD), WORLD) == {serve.visit}
    assert withheld(ahead, WORLD, serve) == PassedBy(serve.visit, Why.CAPACITY, "owes")
